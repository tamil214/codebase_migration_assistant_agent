# Codebase Migration Assistant Agent (CB-04)

CB-04 is a full-stack agentic code-migration assistant. It analyzes a legacy
module, plans a migration, generates changes, runs tests in a loop until green,
and keeps diff review behind human approval.

The implementation uses the capstone stack from the handbook: FastAPI, typed
Pydantic models, LangGraph agents with checkpoints and interrupts, RAG over
migration notes and runbooks, MCP-style scoped tools, React 19 + TypeScript
streaming UI, evaluation harnesses, guardrails, and containerized deployment.

## What it does

- **Ingest** markdown/CSV/REST migration notes, plans, and review checklists into
  a validated corpus.
- **Retrieve** legacy-module and migration guidance from Chroma with deterministic
  hash embeddings for offline tests.
- **Answer** migration questions through `/ask` and `/ask/stream` with citations.
- **Summarize** migration records through `/summarize` and the prompt golden set.
- **Plan and review** migrations through bounded ReAct, LangGraph, and
  supervisor/team agent graphs.
- **Approve writes** before `update_ticket_status` or `add_ticket_note` mutate
  the migration corpus.
- **Report** domain-specific brief artifact via /report.
- **Evaluate** retrieval and prompt quality against golden sets.
- **Deploy** the React client and FastAPI service from one container.

## Project layout

```text
src/migration_assistant/
├── api.py                 # FastAPI app, SSE endpoints, agent endpoints
├── ingest/                # markdown/csv/rest loaders, settings, quality checks
├── llm/                   # provider client, schemas, telemetry, chat model
├── rag/                   # chunking, embeddings, Chroma store, LCEL pipeline
├── agent/                 # ReAct, LangGraph, team supervisor, tools
├── prompts/               # versioned prompts + golden-set regression
└── models/                # corpus, document, ticket/migration, agent run models

tests/                     # 139 pytest cases, >=80% coverage gate
golden/                    # prompt regression cases
eval/                      # RAG corpus + evaluation cases + report
web/                       # React 19 + TypeScript client (68 vitest cases)
```

## Setup

Prerequisites: `uv`, Python 3.12+, Node.js 20+, and `npm.cmd` on Windows.

```powershell
uv sync
cd web
npm.cmd ci
cd ..
```

Optional LLM configuration is read from `MIGRATION_*` environment variables or a
gitignored `.env`. Tests use deterministic fake providers and never call a real
LLM.

## Run

Backend:

```powershell
uv run uvicorn migration_assistant.api:app --reload
```

Frontend:

```powershell
cd web
npm.cmd run dev
```

The web client expects the API at `http://localhost:8000`; override with
`VITE_MIGRATION_API_URL` when needed.

## Gates

Python gate from the project root:

```powershell
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest
```

Expected result: `139 passed`, coverage above 80%.

Web gate from `web/`:

```powershell
npm.cmd run check
npm.cmd run test:coverage
```

`npm.cmd run check` runs oxlint, 68 Vitest cases, TypeScript build, Vite build,
and the bundle budget check.

## API surface

- `GET /health` — liveness probe
- `POST /ingest` — load markdown/CSV/REST sources
- `GET /documents` — list ingested migration documents
- `POST /summarize` — schema-validated migration summary
- `POST /chat/stream` — SSE free-text chat
- `POST /ask` — grounded RAG answer with citations
- `POST /ask/stream` — SSE grounded RAG answer
- `POST /agent` and `/agent/stream` — bounded ReAct agent
- `POST /agent/graph`, `/agent/graph/resume`, `/agent/graph/stream` — LangGraph
  agent with checkpoint resume and approval interrupts
- `POST /agent/team`, `/agent/team/resume`, `/agent/team/stream` — supervisor +
  specialist team with write approval gates
- `GET /telemetry` — LLM token/cost telemetry

## CB-04 mapping

| Brief requirement | Implementation |
| --- | --- |
| Analyse a legacy module | Legacy-module eval capstone, `/summarize`, agent tools, retrieval synonyms |
| Plan a migration | Migration plan corpus, prompts, team graph specialists |
| Generate changes | Agent tools and write tools mutate the migration corpus behind approval |
| Run tests in a loop until green | Test-strategy corpus, bounded agent loops, diff review checklist |
| Diff review UI | React agent panels stream steps, interrupts, and approvals |

## Evaluation and guardrails

- Golden prompt sets live in `golden/` and are scored by
  `src/migration_assistant/prompts/golden.py`.
- RAG evaluation cases live in `eval/rag_eval.json`; regenerate the report with
  `uv run python scripts/rag_eval.py`.
- Agents are bounded by step budgets, cost caps, termination reasons, and
  approval interrupts.
- The calculator tool uses an AST whitelist, not `eval`.
- Write tools mutate only the in-memory corpus and always require approval.

## Deployment

`Dockerfile` builds the React client and serves it from FastAPI. `docker-compose.yml`
runs the full stack on port 8000.

```powershell
docker compose up --build
```

## Capstone evidence

Day-21/Day-23 artifacts live in capstone/:

- capstone/solution_design.md — brief decomposition, topology, UI wireframe, eval plan
- capstone/evaluation_plan.md — golden set, RAG eval, metrics
- capstone/evaluation_cost_report.md — measured metrics and cost controls
- capstone/red_team_report.md — attacks, mitigations, residual risks
- capstone/architecture_note.md — components, guardrails, deployment, rollback
- .github/workflows/ci.yml — lint, typecheck, test, and web gates

## Notes

- The domain model still uses `Ticket`/`ticket_id` names internally; in CB-04
  these represent migration records. The API and UI language is migration-first.
- `.migration_vectors/` and `eval/_vectors/` are generated Chroma data and are
  gitignored.