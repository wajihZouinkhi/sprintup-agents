"""SprintUp FastAPI entrypoint.

Endpoints:
    GET  /health           - liveness probe
    GET  /agents           - list available agents and current routing rules
    POST /chat             - send a message to the orchestrator (JSON response)
    POST /chat/stream      - same, but Server-Sent Events stream (token-by-token)
"""

from __future__ import annotations

import logging
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any, Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from pydantic import BaseModel, Field
from sse_starlette.sse import EventSourceResponse

from src.agents.orchestrator import create_orchestrator
from src.config import SETTINGS
from src.database.db import (
    finish_agent_run,
    get_activity_dict,
    get_syllabus_dict,
    init_db,
    list_activities_dicts,
    list_syllabuses_dicts,
    list_units_dicts,
    log_event,
    start_agent_run,
)

logging.basicConfig(level=SETTINGS.log_level, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger(__name__)

_orchestrator = None


def get_orchestrator():
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = create_orchestrator()
    return _orchestrator


@asynccontextmanager
async def lifespan(app: FastAPI):
    log.info("Starting SprintUp API on %s:%s", SETTINGS.api_host, SETTINGS.api_port)
    await init_db()
    get_orchestrator()  # eager-build so first request isn't slow
    yield
    log.info("Shutting down SprintUp API")


app = FastAPI(
    title="SprintUp Multi-Agent API",
    version="0.1.0",
    description=(
        "5 specialised agents + an orchestrator that routes user messages to "
        "the right one. MCP-aware activity generation, RAG-based duplicate "
        "detection, and SSE streaming included."
    ),
    lifespan=lifespan,
)


# CORS — frontends in development typically run on a different port. Keep the
# rule wide-open for now; lock it down in production.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------- Schemas ----------


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    user_role: Literal["student", "teacher", "admin"] = "student"
    session_id: str | None = None


class ChatResponse(BaseModel):
    session_id: str
    response: str
    agent_used: str
    decision: dict[str, Any] | None = None


class AgentInfo(BaseModel):
    name: str
    description: str
    tools: list[str]


# ---------- Helpers ----------


def _last_ai_text(messages: list[BaseMessage]) -> str:
    for m in reversed(messages):
        if isinstance(m, AIMessage):
            content = m.content
            if isinstance(content, str):
                return content
            if isinstance(content, list):
                # Some providers return content as a list of blocks.
                texts = [b.get("text", "") for b in content if isinstance(b, dict)]
                return "".join(texts)
    return ""


# ---------- Endpoints ----------


@app.get("/health")
async def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "agents": 6,
        "openai_configured": bool(SETTINGS.openai_api_key),
        "openai_base_url": SETTINGS.openai_base_url,
        "models": {
            "supervisor": SETTINGS.supervisor_tier.model,
            "writer": SETTINGS.writer_tier.model,
            "critic": SETTINGS.critic_tier.model,
            "utility": SETTINGS.utility_tier.model,
        },
    }


@app.get("/agents", response_model=list[AgentInfo])
async def agents() -> list[AgentInfo]:
    return [
        AgentInfo(
            name="activity_agent",
            description="Generates new activities from scratch (no curriculum context).",
            tools=["search_educational_content", "build_pedagogical_plan"],
        ),
        AgentInfo(
            name="activity_mcp_agent",
            description="Generates activities with curriculum awareness and dedup.",
            tools=[
                "mcp_get_syllabus",
                "mcp_list_units",
                "mcp_list_activities",
                "mcp_find_similar_activities",
                "mcp_create_activity",
                "build_pedagogical_plan",
            ],
        ),
        AgentInfo(
            name="teacher_agent",
            description="Reviews submissions, writes feedback, generates teaching materials.",
            tools=[
                "mcp_get_activity",
                "mcp_get_submissions",
                "mcp_get_student_progress",
                "mcp_save_feedback",
            ],
        ),
        AgentInfo(
            name="student_agent",
            description="Helps a student learn (hints, explanations, recommendations).",
            tools=["mcp_get_student_progress", "mcp_get_syllabus", "mcp_get_activity"],
        ),
        AgentInfo(
            name="admin_agent",
            description="Reports, analytics, user-management.",
            tools=[
                "mcp_get_enrollment_report",
                "mcp_get_completion_report",
                "mcp_get_content_report",
                "mcp_get_user_stats",
            ],
        ),
        AgentInfo(
            name="orchestrator",
            description="Routes user messages to the right specialised agent.",
            tools=[],
        ),
    ]


@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest) -> ChatResponse:
    session_id = req.session_id or f"sess-{uuid.uuid4().hex[:12]}"
    run_id = await start_agent_run(
        session_id=session_id,
        agent="orchestrator",
        user_role=req.user_role,
        user_message=req.message,
    )
    try:
        result = await get_orchestrator().ainvoke(
            {
                "messages": [HumanMessage(content=req.message)],
                "user_role": req.user_role,
                "session_id": session_id,
                "hop_count": 0,
            }
        )
    except Exception as exc:  # pragma: no cover - defensive
        log.exception("Orchestrator failed")
        await finish_agent_run(run_id=run_id, status="error", error=str(exc))
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    response_text = _last_ai_text(result.get("messages", []))
    agent_used = result.get("current_agent", "unknown")
    decision = result.get("decision")

    await log_event(run_id=run_id, kind="agent_used", data={"agent": agent_used})
    await finish_agent_run(run_id=run_id, status="ok")

    return ChatResponse(
        session_id=session_id,
        response=response_text or "(no response generated)",
        agent_used=agent_used,
        decision=decision,
    )


@app.get("/library/syllabi")
async def library_syllabi() -> list[dict[str, Any]]:
    return await list_syllabuses_dicts()


@app.get("/library/syllabi/{syllabus_id}")
async def library_syllabus(syllabus_id: str) -> dict[str, Any]:
    syl = await get_syllabus_dict(syllabus_id)
    if syl is None:
        raise HTTPException(status_code=404, detail=f"Syllabus '{syllabus_id}' not found")
    return syl


@app.get("/library/syllabi/{syllabus_id}/units")
async def library_units(syllabus_id: str) -> list[dict[str, Any]]:
    return await list_units_dicts(syllabus_id)


@app.get("/library/units/{unit_id}/activities")
async def library_unit_activities(unit_id: str) -> list[dict[str, Any]]:
    return await list_activities_dicts(unit_id)


@app.get("/library/activities/{activity_id}")
async def library_activity(activity_id: str) -> dict[str, Any]:
    act = await get_activity_dict(activity_id)
    if act is None:
        raise HTTPException(status_code=404, detail=f"Activity '{activity_id}' not found")
    return act


@app.post("/chat/stream")
async def chat_stream(req: ChatRequest):
    """SSE stream — emits typed events while the orchestrator runs.

    Event types (subset of the FINAL_MPFE chunk taxonomy):
      ``data-decision``  — routing decision JSON
      ``data-agent``     — which agent is now running
      ``text-delta``     — incremental text chunks
      ``finish``         — final ``{ "agent_used": "..." }``
    """
    session_id = req.session_id or f"sess-{uuid.uuid4().hex[:12]}"

    async def generator() -> AsyncIterator[dict[str, Any]]:
        # 2KB padding frame to flush proxy buffers (FINAL_MPFE pattern).
        yield {"event": "padding", "data": " " * 2048}

        async for chunk in get_orchestrator().astream_events(
            {
                "messages": [HumanMessage(content=req.message)],
                "user_role": req.user_role,
                "session_id": session_id,
                "hop_count": 0,
            },
            version="v2",
        ):
            kind = chunk.get("event")
            name = chunk.get("name", "")
            data = chunk.get("data", {})

            if kind == "on_chat_model_stream":
                token = ""
                payload = data.get("chunk")
                if payload is not None:
                    token = getattr(payload, "content", "") or ""
                if token:
                    yield {"event": "text-delta", "data": token}
            elif kind == "on_chain_end" and name in {
                "router",
                "activity_agent",
                "activity_mcp_agent",
                "teacher_agent",
                "student_agent",
                "admin_agent",
            }:
                output = data.get("output") or {}
                yield {
                    "event": "data-agent",
                    "data": str(
                        {
                            "node": name,
                            "current_agent": output.get("current_agent"),
                            "decision": output.get("decision"),
                        }
                    ),
                }

        yield {"event": "finish", "data": "{\"status\":\"done\"}"}

    return EventSourceResponse(generator())
