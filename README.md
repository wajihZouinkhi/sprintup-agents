# SprintUp — Multi-Agent AI Education Platform

SprintUp is an AI-powered curriculum-authoring platform: 5 specialised
agents + 1 orchestrator + 3 MCP servers + a FastAPI backend, all wired
together through LangGraph.

The architecture is inspired by the production
[FINAL_MPFE](https://github.com/hamdisoudani/FINAL_MPFE) project and the
SprintUp Development Guide, but adapted to a single-language Python stack
that's quick to run locally and easy to deploy.

---

## What's inside

| Component | File | Job |
|---|---|---|
| **#1 Activity Generation Agent** | `src/agents/activity_agent.py` | Generates new activities from scratch (no curriculum context). |
| **#2 Activity Generation Agent + MCP** | `src/agents/activity_mcp_agent.py` | Reads existing curriculum, runs RAG-based duplicate detection, then writes new activities back via MCP. |
| **#3 Teacher Assistant Agent** | `src/agents/teacher_agent.py` | Reviews submissions, writes feedback, drafts lesson plans. |
| **#4 Student Assistant Agent** | `src/agents/student_agent.py` | Read-only. Hints, explanations, "what to study next". Never reveals direct answers. |
| **#5 Admin Assistant Agent** | `src/agents/admin_agent.py` | Reports, analytics, user management. |
| **#6 Orchestrator** | `src/agents/orchestrator.py` | Routes user messages to the right specialist. Discriminated-union decision schema, hop cap. |
| Curriculum MCP server | `src/mcp_servers/curriculum_server.py` | CRUD over syllabus -> unit -> activity. |
| Student-data MCP server | `src/mcp_servers/student_data_server.py` | Submissions, progress, feedback. |
| Analytics MCP server | `src/mcp_servers/analytics_server.py` | Enrollment, completion, content footprint. |
| FastAPI server | `src/main.py` | `/chat`, `/chat/stream` (SSE), `/agents`, `/health`. |
| Vector store | `src/tools/vector_search.py` | ChromaDB + OpenAI embeddings — duplicate detection. |
| Persistence | `src/database/db.py` | SQLAlchemy 2.x async over SQLite (default) or any URL. |

---

## Quick start

```bash
# 1. Install
pip install poetry
poetry install

# 2. Configure
cp .env.example .env
# Edit .env and put your OpenAI API key in OPENAI_API_KEY=...

# 3. Initialise the database with sample data
bash scripts/seed_db.sh

# 4. Run the API
bash scripts/run_api.sh
# -> http://localhost:8000/docs (Swagger UI)
```

### Try the agents

```bash
# #1 Activity Generation (no MCP context)
curl -s http://localhost:8000/chat -H 'Content-Type: application/json' -d '{
  "message": "Generate 3 grade-6 fraction exercises, difficulty 3",
  "user_role": "teacher"
}' | jq

# #2 Activity Generation + MCP (reads curriculum, dedups, writes back)
curl -s http://localhost:8000/chat -H 'Content-Type: application/json' -d '{
  "message": "Add a new exercise about quadratic equations to unit-001 of syl-001 — make sure no duplicate exists",
  "user_role": "teacher"
}' | jq

# #3 Teacher Assistant
curl -s http://localhost:8000/chat -H 'Content-Type: application/json' -d '{
  "message": "Review submission sub-001 from student-001 and write feedback",
  "user_role": "teacher"
}' | jq

# #4 Student Assistant
curl -s http://localhost:8000/chat -H 'Content-Type: application/json' -d '{
  "message": "I do not understand how to solve 2x + 5 = 13, can you help me?",
  "user_role": "student"
}' | jq

# #5 Admin Assistant
curl -s http://localhost:8000/chat -H 'Content-Type: application/json' -d '{
  "message": "Give me an enrollment + completion dashboard",
  "user_role": "admin"
}' | jq
```

Hit `POST /chat/stream` for an SSE stream — typed events follow the
FINAL_MPFE chunk taxonomy (`text-delta`, `data-agent`, `finish`).

---

## Running the MCP servers stand-alone

The agents call MCP tools **in-process** by default (zero overhead). To
expose them to external MCP clients (Claude Desktop, Cursor, the MCP
Inspector, …) run them as separate processes:

```bash
# stdio (default — Claude Desktop / Cursor)
bash scripts/run_curriculum_mcp.sh

# HTTP (production)
MCP_TRANSPORT=streamable-http MCP_HTTP_PORT=8001 \
  poetry run python -m src.mcp_servers.curriculum_server
```

Claude Desktop config snippet (`~/Library/Application Support/Claude/claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "sprintup-curriculum": {
      "command": "bash",
      "args": ["/absolute/path/to/sprintup-agents/scripts/run_curriculum_mcp.sh"]
    }
  }
}
```

---

## Architecture decisions

This project bakes in the high-leverage patterns from FINAL_MPFE:

1. **Tiered LLMs** (`src/config.py`) — supervisor / writer / critic / utility,
   each independently configurable. Use GPT-4o for routing and a cheaper
   model for utility tasks.
2. **Discriminated-union routing** (`src/agents/orchestrator.py`) — the
   supervisor produces a typed JSON decision instead of free-form text.
3. **Supervisor hop cap** — prevents an LLM from looping between agents
   indefinitely. Configurable via `SUPERVISOR_HOPS_MAX` (default 4).
4. **Idempotency by convention** (`src/tools/curriculum_tools.py`) — every
   write tool's docstring spells out the required *list-before-create*
   sequence; the agent prompt enforces it.
5. **Read/write tool split** — read tools return lightweight metadata,
   write tools do exactly one mutation. Heavy bodies are fetched only
   on demand via `mcp_get_activity`.
6. **Structured prompts** (`src/agents/base_agent.structured_prompt`) —
   every agent prompt has the same 6-section template
   (Identity / Tools / Workflow / Output schema / Quality bar / Rules).
7. **Single source of truth for schemas** (`src/models/`) — Pydantic
   models are shared by agents, MCP servers, and the API layer (the
   Python equivalent of MPFE's `packages/shared` Zod package).
8. **RAG-based duplicate detection** (`src/tools/vector_search.py`) —
   ChromaDB + OpenAI embeddings, integrated directly into the MCP
   write path so every new activity is automatically indexed.
9. **Observability tables** (`agent_runs`, `agent_run_events`) — every
   `/chat` call writes a run row + event log, ready for downstream
   dashboards.

---

## Layout

```
sprintup-agents/
|-- pyproject.toml
|-- .env.example
|-- README.md
|-- scripts/
|   |-- run_api.sh
|   |-- run_curriculum_mcp.sh
|   |-- run_student_data_mcp.sh
|   |-- run_analytics_mcp.sh
|   `-- seed_db.sh
|-- src/
|   |-- config.py
|   |-- main.py
|   |-- agents/
|   |   |-- base_agent.py
|   |   |-- activity_agent.py
|   |   |-- activity_mcp_agent.py
|   |   |-- teacher_agent.py
|   |   |-- student_agent.py
|   |   |-- admin_agent.py
|   |   `-- orchestrator.py
|   |-- mcp_servers/
|   |   |-- curriculum_server.py
|   |   |-- student_data_server.py
|   |   `-- analytics_server.py
|   |-- models/
|   |   |-- curriculum.py
|   |   `-- users.py
|   |-- tools/
|   |   |-- curriculum_tools.py
|   |   |-- student_tools.py
|   |   |-- analytics_tools.py
|   |   |-- search_tools.py
|   |   `-- vector_search.py
|   `-- database/
|       |-- db.py
|       `-- seed.py
`-- tests/
    |-- test_models.py
    |-- test_database.py
    |-- test_orchestrator_routing.py
    `-- test_config.py
```

---

## Tests & lint

```bash
poetry run pytest -q          # unit tests (no LLM, no network)
poetry run ruff check .       # lint
```

The unit tests cover the schemas, the database round-trips, the router
JSON parser, and the settings tier resolution — all without touching
OpenAI, Redis, or Chroma.

---

## Production checklist

- [ ] Set `OPENAI_API_KEY` (or point `OPENAI_BASE_URL` at any compatible provider).
- [ ] Move `DATABASE_URL` from SQLite to Postgres (`postgresql+asyncpg://...`).
- [ ] Run the MCP servers as separate HTTP services (`MCP_TRANSPORT=streamable-http`).
- [ ] Persist Chroma to a real volume (`CHROMA_PERSIST_DIR=/data/chroma`).
- [ ] Front the API with auth (FastAPI dependency injection).
- [ ] Add a frontend (Next.js + Vercel AI SDK works out of the box with `/chat/stream`).
- [ ] Wire `agent_runs` / `agent_run_events` to a dashboard.

---

## License

MIT — see `LICENSE` if added.
