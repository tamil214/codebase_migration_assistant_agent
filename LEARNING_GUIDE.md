# CB-04 Learning Guide — Codebase Migration Assistant Agent

This guide captures the knowledge needed to rebuild CB-04 from the capstone
handbook and the Atlas Copilot scaffold. It is intentionally practical: each
section names the concept, the file that implements it, and the command or code
snippet you can reuse for the next brief.

## 1. Capstone framing

CB-04 is the **Codebase Migration Assistant Agent** brief. The agent must:

- analyze a legacy module,
- plan a migration,
- generate changes,
- run tests in a loop until green,
- support diff review,
- stay inside cost, latency, and safety guardrails.

The capstone is not a tutorial. The scaffold proves the method; the brief proves
transfer. Keep the architecture, replace the domain language, and defend every
design decision.

## 2. Scaffold-to-brief workflow

The reusable workflow for all six CBs is:

1. Extract the handbook PDF to text.
2. Read the brief bank and pick the assigned CB.
3. Copy the Atlas Copilot scaffold into the CB folder, excluding `docs/`,
   `learning-guides/`, `HANDOFF.md`, `.coverage`, `.git`, `node_modules`,
   `dist`, caches, `.atlas_vectors`, `_vectors`, `.env`, and `uv.lock`.
4. Rename package, project, env prefix, product, CLI, class prefix, and
   description.
5. Adapt prompts, tools, eval data, README, and learning guide to the domain.
6. Run Python and web gates.
7. Commit only implementation files, README, and guides.

The rename helper lives at the capstone root:

```powershell
python rename_capstone.py `
  "codebase_migration_assistant_agent" `
  "migration_assistant" `
  "migration-assistant" `
  "MIGRATION" `
  "Migration Assistant" `
  "migration" `
  "Migration" `
  "Legacy code migration planning and test-loop copilot"
```

Important: the helper renames identifiers and product strings, but it does not
invent domain behavior. You still have to update prompts, eval cases, tool
descriptions, and documentation.

## 3. Python backend architecture

### 3.1 FastAPI service

`src/migration_assistant/api.py` is the composition root. It creates `_State`,
which owns settings, HTTP clients, corpus, vector store, LLM client, telemetry,
memory, RAG pipeline, agent tools, and checkpointer.

```python
class _State:
    def __init__(self) -> None:
        self.settings = Settings()
        self.rest_client = httpx.Client(base_url=self.settings.rest_base_url)
        self.corpus = Corpus()
        self.telemetry = TelemetryStore(self.settings.llm_telemetry_path)
        self.vector_store = VectorStore(
            self.settings.vector_db_path,
            embedding_function=embedding,
        )
        self.rag_pipeline = LCELRAGPipeline(
            self.vector_store, self.llm_client, self.settings, memory=self.memory
        )
        self.agent_tools = AgentTools(self.vector_store, self.corpus)
        self.agent_checkpointer = MemorySaver()
```

The lifespan hook stores state on `app.state.migration`:

```python
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.migration = _State()
    yield
    await app.state.migration.aclose()
```

### 3.2 Settings and secrets

`src/migration_assistant/ingest/settings.py` uses `pydantic-settings` with the
`MIGRATION_` prefix. Secrets are `SecretStr`, so they do not leak into logs.

```python
class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="MIGRATION_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    llm_provider: Literal["openai-compatible", "disabled"] = "openai-compatible"
    llm_api_key: SecretStr | None = None
    llm_model: str = "gpt-4o-mini"
    llm_max_cost_usd: float = Field(default=0.01, ge=0)
    vector_db_path: str = ".migration_vectors"
```

For CB-04, the vector path and collection were renamed to migration-specific
values. Keep generated vector directories gitignored.

### 3.3 Ingestion

`src/migration_assistant/ingest/` normalizes markdown, CSV, and REST payloads
into `Corpus`, `Document`, and `Ticket` models. The corpus is the shared state
for RAG retrieval and agent tools.

For migration work, treat `Ticket` as a migration record. The internal name is
still `ticket_id` because renaming the model would break many tests; the API and
UI language is migration-first.

### 3.4 RAG pipeline

The RAG stack has three layers:

- `rag/chunking.py` — deterministic document chunking.
- `rag/store.py` — Chroma vector store with cosine metadata.
- `rag/lcel.py` — LangChain LCEL chain with prompt, model, parser, memory, and
  citation metadata.

CB-04 retrieval was tuned for migration language in
`src/migration_assistant/rag/retrieval.py`:

```python
_SYNONYMS: dict[str, list[str]] = {
    "migration": ["legacy", "modernize", "refactor"],
    "legacy": ["migration", "old", "module"],
    "test": ["tests", "pytest", "green"],
    "diff": ["patch", "review", "change"],
    "module": ["code", "legacy", "migration"],
    "refactor": ["migration", "modernize", "code"],
}
```

The eval corpus in `eval/corpus.json` now includes migration documents such as
`DOC-MIG-LEGACY`, `DOC-MIG-PLAN`, `DOC-MIG-TESTS`, and `DOC-MIG-DIFF`.

### 3.5 LLM client and guardrails

`src/migration_assistant/llm/client.py` wraps the provider with retries, timeout,
structured output validation, cost caps, and telemetry. `MigrationChatModel` in
`llm/chat_model.py` adapts that client to LangChain without bypassing guardrails.

Key guardrails:

- `llm_timeout_seconds`
- `llm_max_retries`
- `llm_max_tokens`
- `llm_max_cost_usd`
- `TelemetryStore` records prompt/completion tokens and estimated cost

### 3.6 Agents

There are three agent styles in the scaffold:

1. **ReAct** — `agent/react.py`, hand-written Thought/Action/Observation loop.
2. **LangGraph** — `agent/graph.py`, explicit state machine with checkpointing
   and `interrupt()` for approval.
3. **Team graph** — `agent/team.py`, supervisor routes to Researcher, Resolver,
   and Writer specialists with scoped tools.

For CB-04, the important guardrail is the write approval gate. Write tools are
only exposed to the Resolver specialist, and the team graph interrupts before
executing them:

```python
payload = {
    "type": "write_approval",
    "tool": tool_name,
    "args": args,
    "reason": reason,
}
interrupt(payload)
```

The React client resumes with `/agent/team/resume` after Approve or Reject.

### 3.7 Tools

`agent/tools.py` defines MCP-style tools. Names and parameters are stable because
tests depend on them; descriptions were updated for migration language.

```python
"knowledge_search": "Search migration notes and knowledge passages..."
"ticket_lookup": "Look up a migration record by its ID."
"update_ticket_status": "Change a migration record's status... CONSEQUENTIAL"
"add_ticket_note": "Append a migration note... CONSEQUENTIAL"
```

The calculator uses `_safe_eval`, an AST whitelist, not Python `eval`.

## 4. Web frontend

`web/` is React 19 + TypeScript + Vite + TanStack Query. Important files:

- `src/api/client.ts` — typed API client; base URL from `VITE_MIGRATION_API_URL`.
- `src/api/schema.d.ts` — generated from FastAPI OpenAPI.
- `src/components/StreamingChatPanel.tsx` — SSE chat UI.
- `src/components/AgentPanel.tsx` — ReAct agent trace UI.
- `src/components/GraphAgentPanel.tsx` — LangGraph interrupt/resume UI.
- `src/components/TeamAgentPanel.tsx` — supervisor/team approval UI.
- `src/auth/token.ts` — demo bearer token storage (`migration_auth_token`).

The UI was updated to say `Migration Assistant`, `CB-04`, `Legacy modules`,
`Test failures`, and `Diff review`.

## 5. Evaluation harnesses

### 5.1 Prompt golden sets

`golden/chat.json` and `golden/ticket_summary.json` contain deterministic cases.
`src/migration_assistant/prompts/golden.py` renders prompts, scores outputs, and
reports accuracy/latency/cost/version mismatches.

CB-04 golden cases cover:

- first legacy module to migrate,
- keeping tests green,
- diff review checks,
- legacy auth module risk,
- strangler fig plan,
- diff review checklist.

### 5.2 RAG evaluation

`eval/rag_eval.json` contains retrieval cases with `relevant_document_ids`,
`answer_keywords`, and optional `allowed_document_ids`. Run:

```powershell
uv run python scripts/rag_eval.py
```

The report is written to `eval/report.json`. For CB-04 it should show migration
cases alongside the original support cases.

## 6. Commands

Python gate:

```powershell
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest
```

Expected: `139 passed`, coverage above 80%.

Web gate:

```powershell
cd web
npm.cmd ci
npm.cmd run check
npm.cmd run test:coverage
```

Use `npm.cmd`, not `npm`, in PowerShell.

## 7. CB-04-specific changes checklist

- [x] Package renamed to `migration_assistant`.
- [x] Project renamed to `migration-assistant`.
- [x] Env prefix renamed to `MIGRATION_`.
- [x] Product renamed to `Migration Assistant`.
- [x] CLI renamed to `migration`.
- [x] Error classes renamed to `MigrationError` / `MigrationInternalError`.
- [x] Chat model renamed to `MigrationChatModel`.
- [x] App state renamed to `app.state.migration`.
- [x] Vector path renamed to `.migration_vectors`.
- [x] Chroma collection renamed to `migration_documents`.
- [x] Prompts updated to migration language.
- [x] Tool descriptions updated to migration/diff language.
- [x] Eval corpus extended with migration documents.
- [x] RAG eval extended with migration cases.
- [x] Retrieval synonyms extended for migration terms.
- [x] Golden sets replaced with migration cases.
- [x] README rewritten for CB-04.
- [x] Web UI labels updated for migration assistance.

## 8. Pitfalls and fixes

- **PowerShell `&&`**: Windows PowerShell does not support `&&`. Run gate
  commands separately or use `;` with explicit exit-code checks.
- **PDF extraction encoding**: set `PYTHONIOENCODING=utf-8` before running
  `extract_pdf.py` on Windows.
- **Rename leftovers**: search for `atlas`, `Atlas`, `ATLAS`, `app.state.atlas`,
  `.atlas_vectors`, and `atlas_documents` after renaming.
- **Scaffold docs**: do not copy `docs/`, `learning-guides/`, `HANDOFF.md`, or
  `.coverage` from the Atlas project; they are course material, not capstone
  implementation.
- **Line length**: product names can make prompt strings exceed Ruff's 100-char
  limit; wrap strings with `\`.
- **Generated files**: do not commit `.venv`, `node_modules`, `dist`,
  `.migration_vectors`, `eval/_vectors`, caches, or `.env`.
- **Domain depth**: renaming is only the first step. Add domain eval cases,
  synonyms, prompts, and README mapping or the capstone will look like a reskin.

## 9. How to reuse this for CB-05 and CB-06

1. Copy the Atlas scaffold to the next CB folder with the same exclusions.
2. Run `rename_capstone.py` with the next package/project/env/product/CLI/class
   prefix/description.
3. Replace the domain nouns in prompts, tools, eval corpus, golden sets, and
   retrieval synonyms.
4. Keep the agent topology unless the brief demands a different one.
5. Keep the approval gate for any consequential write.
6. Run both gates before committing.
