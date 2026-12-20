# Sales Agent — Mistral Apps Project

An AI-powered sales system built on [Mistral Apps](https://docs.mistral.ai/studio), implementing the LeverageAI sales playbook.

## What this is

This is a complete Mistral Apps project (originally scaffolded as `sales-agent-mist`). It was preserved here in the `claude-radar` repository because the original repository is not yet available in this session.

**To use this code:** Copy the contents of this `sales-agent-mistral/` directory into a new repository, then follow the deployment steps below.

## Features

- **Sales Orchestration Workflow** — Durable workflow implementing the LeverageAI sales process:
  - Cold open (identity, context, observation, permission)
  - 60-second bridge qualification questions
  - LARIC objection handling (Listen, Acknowledge, Restate, Identify, Close)
  - Assistant mode (default) and autonomous mode toggle

- **Sales API** — FastAPI endpoints:
  - `POST /api/sales/briefs` — Generate personalized call briefs
  - `GET /api/sales/playbook` — Get the LeverageAI playbook reference
  - `POST /api/sales/simulator` — Practice objection handling

- **Sales Dashboard** — TanStack Start web UI at `/sales`:
  - Mode toggle (assistant/autonomous)
  - Prospect input form
  - Call brief generation and display
  - Objection handling simulator

## Tech Stack

- **Frontend:** TanStack Start (React)
- **Backend:** FastAPI (Python)
- **Workflows:** Mistral Workflows SDK (`mistralai-workflows`)
- **Database:** Postgres
- **Deployment:** Mistral Apps (managed)

## Deployment

1. Copy this directory's contents to a new GitHub repository
2. Install the Mistral CLI: `curl -fsSL https://mistral.ai/cli/install.sh | bash`
3. Sign in: `mistral login`
4. Set `MISTRAL_API_KEY` in `.env`
5. Install dependencies: `bun run install-all`
6. Run locally: `mistral dev`
7. Deploy: `git push && mistral deploy`

## Project Structure

```
├── apps/
│   ├── web/          # TanStack Start frontend
│   │   └── src/routes/sales.tsx  # Sales dashboard
│   ├── api/          # FastAPI backend
│   │   └── src/api/routers/api/sales.py  # Sales API endpoints
│   └── worker/       # Workflows worker
│       └── src/worker/workflows/sales.py  # Sales orchestration workflow
├── .agents/skills/   # Capability skills (workflows, fastapi, etc.)
├── packages/         # Shared Python packages
├── mistral.json      # App module configuration
└── package.json      # Bun workspace configuration
```

## LeverageAI Sales Playbook

This system implements the sales methodology from the LeverageAI playbook:

1. **Cold Open** — Identity, Context, Observation, Permission
2. **60-Second Bridge** — Three qualification questions
3. **FCL Diagnostic** — Found, Chosen, Lead
4. **Agreement Gate** — Verbal confirmation before pitching
5. **LARIC Objection Handling** — Listen, Acknowledge, Restate, Identify, Close
6. **Close** — Signed scope + payment + next meeting

## License

MIT
