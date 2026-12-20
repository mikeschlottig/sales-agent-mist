"""Sales orchestration workflow for the LeverageAI sales system.

Implements the fixed process from the LeverageAI playbook:
1. Cold open (identity, context, observation, permission)
2. 60-second bridge (three qualification questions)
3. FCL diagnostic (Found, Chosen, Lead)
4. Agreement gate (verbal confirmation before pitching)
5. LARIC objection handling (Listen, Acknowledge, Restate, Identify, Close)
6. Close (signed scope + payment + next meeting)

The workflow supports two modes:
- Assistant mode (default): generates call briefs for a human seller
- Autonomous mode: initiates calls via telephony provider (when configured)
"""

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

import mistralai.workflows as workflows


class SalesMode(str, Enum):
    ASSISTANT = "assistant"
    AUTONOMOUS = "autonomous"


class Prospect(BaseModel):
    name: str
    company: str
    phone: str | None = None
    email: str | None = None
    industry: str | None = None
    location: str | None = None
    website: str | None = None


class SalesInput(BaseModel):
    prospects: list[Prospect] = Field(description="List of prospects to contact")
    mode: SalesMode = Field(default=SalesMode.ASSISTANT, description="Assistant or autonomous mode")
    playbook_context: str = Field(
        default="",
        description="Additional context from the LeverageAI playbook",
    )


class CallBrief(BaseModel):
    prospect_name: str
    company: str
    cold_open: str = Field(description="Identity, context, observation, permission")
    bridge_questions: list[str] = Field(description="Three qualification questions")
    laric_cards: dict[str, dict[str, str]] = Field(description="Objection handling scripts")
    qualification_status: str = Field(description="qualified, disqualified, or pending")
    next_action: str = Field(description="What to do next")


class SalesOutput(BaseModel):
    briefs: list[CallBrief]
    scheduled: list[dict[str, Any]] = Field(default_factory=list)
    log_entries: list[dict[str, Any]] = Field(default_factory=list)
    mode_used: SalesMode


# LeverageAI playbook: cold open templates
COLD_OPEN_TEMPLATE = """Hey {name}, {sender} with Leverage AI here in {region}. I was looking at how your business shows up for people searching for {trade} around {town}, and I noticed something I thought you'd want to see. Did I catch you with 60 seconds?"""

# LeverageAI playbook: 60-second bridge questions
BRIDGE_QUESTIONS = [
    "How important is Google or Maps for bringing in new customers?",
    "Are you actively trying to grow, or already about as busy as you want to be?",
    "What kind of customer or job would you most like more of?",
]

# LeverageAI playbook: LARIC objection cards
LARIC_CARDS = {
    "need_to_think": {
        "listen": "Let them finish, then pause a full beat. Don't rescue the silence.",
        "acknowledge": "That's fair. It's a real decision and you should be sure.",
        "restate": "Use the anchor step with their own numbers, then confirm: 'Does that sound right to you?'",
        "identify": "Usually when someone needs to think it over, it's one of four things: the investment, whether it'll work, the timing, or who's doing the work. Which is it for you?",
        "close": "Book the decision, not another chat: 'What would you need to see to say yes or no? Let's put 15 minutes on Thursday to go through it.'",
    },
    "have_seo_company": {
        "listen": "Don't flinch or compete. Let them describe what they have.",
        "acknowledge": "Good. Glad someone's on it. Most owners who are serious about growing already have someone.",
        "restate": "I'm not asking you to change anything. Then point at the gap SEO vendors often leave.",
        "identify": "What are they primarily responsible for? Do they manage your Google Business Profile? Track local map rankings?",
        "close": "Keep your SEO company. Let me show you the form flow and the map view in 15 minutes.",
    },
    "talk_to_partner": {
        "listen": "Let them explain who the partner is and what role they play.",
        "acknowledge": "That makes sense. It's a decision you'd make together.",
        "restate": "So the piece to run by [Name] is fixing the lead flow and what it's worth to the business?",
        "identify": "If it were only up to you, where would you land? What do you think [Name] will ask first?",
        "close": "Let's get [Name] on a 15-minute call so they hear the numbers from the source.",
    },
    "send_info": {
        "listen": "Don't argue. Note the tone: rushed, curious, or dismissive.",
        "acknowledge": "Happy to.",
        "restate": "Before I send a generic brochure that won't mean much, what specifically would help?",
        "identify": "What would you do with it, and who else would look at it?",
        "close": "Best: book the diagnostic. Fallback: send a one-page custom finding today and lock a follow-up.",
    },
    "too_expensive": {
        "listen": "Let them finish. Don't defend the price.",
        "acknowledge": "I hear you. It's real money.",
        "restate": "When you say expensive, is it cash flow right now, not sure the return justifies it, or comparing it to something else?",
        "identify": "Which of these is it: cash flow, value, competitor quote, or scope?",
        "close": "Confirm scope, start date and first payment. Descope before discounting.",
    },
}


@workflows.activity()
async def generate_call_brief(prospect: Prospect, mode: SalesMode) -> CallBrief:
    """Generate a personalized call brief using the LeverageAI playbook."""
    # Extract trade/industry and location for personalization
    trade = prospect.industry or "your services"
    town = prospect.location or "your area"
    sender = "Mike"  # TODO: Make configurable
    region = "Southern Oregon"  # TODO: Make configurable

    cold_open = COLD_OPEN_TEMPLATE.format(
        name=prospect.name,
        sender=sender,
        region=region,
        trade=trade,
        town=town,
    )

    # Determine qualification status based on available data
    has_phone = prospect.phone is not None
    has_industry = prospect.industry is not None
    qualification_status = "pending"
    if has_phone and has_industry:
        qualification_status = "ready_for_outreach"

    next_action = "Review call brief and make call" if mode == SalesMode.ASSISTANT else "Initiate automated call"

    return CallBrief(
        prospect_name=prospect.name,
        company=prospect.company,
        cold_open=cold_open,
        bridge_questions=BRIDGE_QUESTIONS,
        laric_cards=LARIC_CARDS,
        qualification_status=qualification_status,
        next_action=next_action,
    )


@workflows.activity()
async def schedule_appointment(
    prospect: Prospect,
    available_slots: list[str],
) -> dict[str, Any]:
    """Schedule a diagnostic appointment via Google Calendar.

    TODO: Integrate with Google Calendar connector when credentials are configured.
    """
    # Placeholder: In production, this would call the Google Calendar API
    # to create a 15-minute diagnostic event
    slot = available_slots[0] if available_slots else "To be scheduled"
    return {
        "prospect": prospect.name,
        "company": prospect.company,
        "scheduled_for": slot,
        "duration_minutes": 15,
        "status": "pending_calendar_integration",
    }


@workflows.activity()
async def log_interaction(
    prospect: Prospect,
    action: str,
    outcome: str,
    notes: str = "",
) -> dict[str, Any]:
    """Log a sales interaction for tracking and analysis."""
    return {
        "prospect": prospect.name,
        "company": prospect.company,
        "action": action,
        "outcome": outcome,
        "notes": notes,
        "timestamp": "recorded_by_workflow",
    }


@workflows.workflow.define(name="sales-outreach")
class SalesOutreachWorkflow:
    @workflows.workflow.entrypoint
    async def run(self, input: SalesInput) -> SalesOutput:
        briefs: list[CallBrief] = []
        scheduled: list[dict[str, Any]] = []
        log_entries: list[dict[str, Any]] = []

        for prospect in input.prospects:
            # Step 1: Generate call brief
            brief = await generate_call_brief(prospect, input.mode)
            briefs.append(brief)

            # Step 2: Log the brief generation
            log = await log_interaction(
                prospect=prospect,
                action="call_brief_generated",
                outcome=brief.qualification_status,
                notes=f"Mode: {input.mode}",
            )
            log_entries.append(log)

            # Step 3: In autonomous mode, initiate call (placeholder for telephony)
            if input.mode == SalesMode.AUTONOMOUS:
                # TODO: Integrate with telephony provider (Twilio, etc.)
                log_entries.append({
                    "prospect": prospect.name,
                    "action": "call_initiated",
                    "outcome": "pending_telephony_integration",
                    "notes": "Autonomous mode requires telephony provider credentials",
                })

            # Step 4: If qualified, schedule appointment
            if brief.qualification_status == "ready_for_outreach":
                appointment = await schedule_appointment(
                    prospect=prospect,
                    available_slots=[],  # TODO: Fetch from Google Calendar
                )
                scheduled.append(appointment)

        return SalesOutput(
            briefs=briefs,
            scheduled=scheduled,
            log_entries=log_entries,
            mode_used=input.mode,
        )
