"""Sales agent API endpoints.

Provides endpoints for:
- Generating sales call briefs
- Managing the assistant/autonomous mode toggle
- Running the objection handling simulator
- Logging sales interactions

Mounted at /api/sales by the file-based router.
"""

from enum import Enum
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

router = APIRouter()


class SalesMode(str, Enum):
    ASSISTANT = "assistant"
    AUTONOMOUS = "autonomous"


class ProspectIn(BaseModel):
    name: str
    company: str
    phone: str | None = None
    email: str | None = None
    industry: str | None = None
    location: str | None = None
    website: str | None = None


class SalesRequest(BaseModel):
    prospects: list[ProspectIn]
    mode: SalesMode = SalesMode.ASSISTANT


class CallBriefOut(BaseModel):
    prospect_name: str
    company: str
    cold_open: str
    bridge_questions: list[str]
    laric_cards: dict[str, dict[str, str]]
    qualification_status: str
    next_action: str


class SalesResponse(BaseModel):
    briefs: list[CallBriefOut]
    mode_used: SalesMode
    message: str


# LeverageAI playbook constants
BRIDGE_QUESTIONS = [
    "How important is Google or Maps for bringing in new customers?",
    "Are you actively trying to grow, or already about as busy as you want to be?",
    "What kind of customer or job would you most like more of?",
]

LARIC_CARDS = {
    "need_to_think": {
        "objection": "Need to think about it",
        "listen": "Let them finish, then pause a full beat. Don't rescue the silence.",
        "acknowledge": "That's fair. It's a real decision and you should be sure.",
        "restate": "Use the anchor step with their own numbers, then confirm.",
        "identify": "Is it the investment, whether it'll work, the timing, or who's doing the work?",
        "close": "Book the decision: 'What would you need to see to say yes or no?'",
    },
    "have_seo_company": {
        "objection": "We have an SEO company",
        "listen": "Don't flinch or compete. Let them describe what they have.",
        "acknowledge": "Good. Glad someone's on it.",
        "restate": "I'm not asking you to change anything.",
        "identify": "What are they primarily responsible for? GBP? Local grids? Lead flows?",
        "close": "Keep your SEO company. Let me show you a second opinion in 15 minutes.",
    },
    "talk_to_partner": {
        "objection": "I need to talk to my partner",
        "listen": "Let them explain who the partner is.",
        "acknowledge": "That makes sense. It's a decision you'd make together.",
        "restate": "So the piece to run by [Name] is fixing the lead flow?",
        "identify": "If it were only up to you, where would you land?",
        "close": "Let's get [Name] on a 15-minute call.",
    },
    "send_info": {
        "objection": "Send me some info",
        "listen": "Don't argue. Note the tone.",
        "acknowledge": "Happy to.",
        "restate": "What specifically would help: pricing, how it works, or examples?",
        "identify": "What would you do with it, and who else would look at it?",
        "close": "Book the diagnostic, or send a custom finding and lock a follow-up.",
    },
    "too_expensive": {
        "objection": "Too expensive",
        "listen": "Let them finish. Don't defend the price.",
        "acknowledge": "I hear you. It's real money.",
        "restate": "Is it cash flow, value, competitor, or scope?",
        "identify": "Which of these is it?",
        "close": "Descope before discounting. Confirm scope and first payment.",
    },
}

COLD_OPEN_TEMPLATE = (
    "Hey {name}, Mike with Leverage AI here in Southern Oregon. "
    "I was looking at how your business shows up for people searching for {trade} around {town}, "
    "and I noticed something I thought you'd want to see. Did I catch you with 60 seconds?"
)


@router.post(
    "/briefs",
    operation_id="generate_sales_briefs",
    summary="Generate sales call briefs for prospects",
    response_model=SalesResponse,
)
async def generate_briefs(request: SalesRequest) -> SalesResponse:
    """Generate personalized call briefs using the LeverageAI sales playbook.

    Each brief includes:
    - Cold open script (identity, context, observation, permission)
    - 60-second bridge qualification questions
    - LARIC objection handling cards
    - Qualification status and next action
    """
    briefs: list[CallBriefOut] = []

    for prospect in request.prospects:
        trade = prospect.industry or "your services"
        town = prospect.location or "your area"

        cold_open = COLD_OPEN_TEMPLATE.format(
            name=prospect.name,
            trade=trade,
            town=town,
        )

        has_contact = prospect.phone is not None or prospect.email is not None
        has_industry = prospect.industry is not None
        status = "ready_for_outreach" if has_contact and has_industry else "pending"

        next_action = (
            "Review brief and make call"
            if request.mode == SalesMode.ASSISTANT
            else "Initiate automated call (requires telephony)"
        )

        briefs.append(
            CallBriefOut(
                prospect_name=prospect.name,
                company=prospect.company,
                cold_open=cold_open,
                bridge_questions=BRIDGE_QUESTIONS,
                laric_cards=LARIC_CARDS,
                qualification_status=status,
                next_action=next_action,
            )
        )

    message = (
        f"Generated {len(briefs)} call brief(s) in {request.mode} mode. "
        + (
            "Review and use these briefs for your calls."
            if request.mode == SalesMode.ASSISTANT
            else "Autonomous mode requires telephony provider configuration."
        )
    )

    return SalesResponse(
        briefs=briefs,
        mode_used=request.mode,
        message=message,
    )


@router.get(
    "/playbook",
    operation_id="get_sales_playbook",
    summary="Get the LeverageAI sales playbook reference",
)
async def get_playbook() -> dict[str, Any]:
    """Return the LeverageAI sales playbook constants for reference."""
    return {
        "bridge_questions": BRIDGE_QUESTIONS,
        "laric_cards": LARIC_CARDS,
        "cold_open_template": COLD_OPEN_TEMPLATE,
        "process": [
            "1. Cold open: Identity, Context, Observation, Permission",
            "2. 60-second bridge: Three qualification questions",
            "3. FCL diagnostic: Found, Chosen, Lead",
            "4. Agreement gate: Verbal confirmation before pitching",
            "5. LARIC objection handling",
            "6. Close: Signed scope + payment + next meeting",
        ],
    }


class SimulatorRequest(BaseModel):
    objection_type: str = Field(
        description="Type of objection: need_to_think, have_seo_company, talk_to_partner, send_info, too_expensive"
    )
    prospect_name: str = "Prospect"


class SimulatorResponse(BaseModel):
    objection: str
    laric_steps: dict[str, str]
    practice_tip: str


@router.post(
    "/simulator",
    operation_id="run_objection_simulator",
    summary="Practice objection handling with LARIC framework",
    response_model=SimulatorResponse,
)
async def run_simulator(request: SimulatorRequest) -> SimulatorResponse:
    """Run the objection handling simulator.

    Provides the LARIC framework steps for a given objection type,
    allowing users to practice their responses.
    """
    card = LARIC_CARDS.get(request.objection_type)
    if not card:
        return SimulatorResponse(
            objection="Unknown objection type",
            laric_steps={},
            practice_tip=f"Available types: {', '.join(LARIC_CARDS.keys())}",
        )

    return SimulatorResponse(
        objection=card["objection"],
        laric_steps={
            "Listen": card["listen"],
            "Acknowledge": card["acknowledge"],
            "Restate/Reframe": card["restate"],
            "Identify/Isolate": card["identify"],
            "Close": card["close"],
        },
        practice_tip=(
            f"Practice responding to '{card['objection']}' as {request.prospect_name}. "
            "Follow the LARIC sequence: Listen, Acknowledge, Restate, Identify, Close. "
            "Improvise the language, never the process."
        ),
    )
