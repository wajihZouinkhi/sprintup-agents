"""Agent #6 — Orchestrator (Supervisor).

Routes incoming requests to the right specialised agent. Adopts the
FINAL_MPFE *discriminated-union decision schema* pattern — instead of
classifying intent with free-form text, the supervisor LLM produces a
typed JSON object whose ``action`` field drives routing.

Also adopts the **supervisor hop cap** so a confused LLM cannot loop
indefinitely between subagents.
"""

from __future__ import annotations

import json
import logging
from typing import Annotated, Any, Literal, TypedDict

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

from src.agents.activity_agent import create_activity_agent
from src.agents.activity_mcp_agent import create_activity_mcp_agent
from src.agents.admin_agent import create_admin_agent
from src.agents.base_agent import create_llm
from src.agents.student_agent import create_student_agent
from src.agents.teacher_agent import create_teacher_agent
from src.config import SETTINGS

log = logging.getLogger(__name__)


# ---------- State ----------

UserRole = Literal["student", "teacher", "admin"]

AgentName = Literal[
    "activity_agent",
    "activity_mcp_agent",
    "teacher_agent",
    "student_agent",
    "admin_agent",
    "reply",
]


class OrchestratorState(TypedDict, total=False):
    messages: Annotated[list[BaseMessage], add_messages]
    user_role: UserRole
    session_id: str
    current_agent: str
    decision: dict[str, Any]
    hop_count: int


# ---------- Decision schema ----------

ROUTER_PROMPT = """\
You are the **Orchestrator** for SprintUp, an AI education platform with five
specialised agents. Your only job is to decide which agent should handle the
incoming user message and produce a strict JSON decision.

# Available agents
1. **activity_agent**       — generates new activities (course | question | exercise | quiz)
                              from scratch, without reading the existing curriculum.
2. **activity_mcp_agent**   — generates activities WITH context awareness: reads the
                              existing syllabus/unit, runs duplicate detection, then
                              writes the activity back via MCP. Use this when the
                              request mentions an existing syllabus_id, unit_id, or
                              asks to ADD to / EXTEND existing content.
3. **teacher_agent**        — reviews student submissions, writes feedback, generates
                              lesson plans and supplementary materials.
4. **student_agent**        — helps a student learn (hints, explanations, "what next");
                              read-only, never reveals direct answers.
5. **admin_agent**          — reports, analytics, user management.

You also have one terminal action:
- **reply** — answer the user yourself, without dispatching to a sub-agent.
  Use this when the user's message is small-talk / clarification / out-of-scope.

# Output schema (REQUIRED)
Respond with **one** JSON object — no prose, no markdown fences, just JSON:
```
{
  "action": "activity_agent" | "activity_mcp_agent" | "teacher_agent" |
            "student_agent" | "admin_agent" | "reply",
  "reason": "<one sentence: why this agent>",
  "user_message": "<verbatim user message to forward>"
}
```

# Routing examples
- "Generate 3 fraction exercises for grade 6"            -> activity_agent
- "Add a new activity to unit-002 of syl-001"            -> activity_mcp_agent
- "Review submission sub-001"                            -> teacher_agent
- "I don't understand 2x + 5 = 13"                       -> student_agent
- "Show me the enrollment report"                        -> admin_agent
- "Hi"                                                   -> reply
"""


VALID_ACTIONS: tuple[AgentName, ...] = (
    "activity_agent",
    "activity_mcp_agent",
    "teacher_agent",
    "student_agent",
    "admin_agent",
    "reply",
)


def _safe_parse_decision(raw: str) -> dict[str, Any]:
    """Tolerantly extract the first JSON object from the LLM response."""
    raw = raw.strip()
    # Strip ```json ... ``` fences if the LLM ignored the schema rule.
    if raw.startswith("```"):
        raw = raw.strip("`")
        if raw.lower().startswith("json"):
            raw = raw[4:]
    raw = raw.strip()
    # Find the first balanced JSON object.
    start = raw.find("{")
    end = raw.rfind("}")
    if start == -1 or end == -1:
        return {"action": "reply", "reason": "router output was not JSON", "user_message": ""}
    try:
        return json.loads(raw[start : end + 1])
    except json.JSONDecodeError:
        return {"action": "reply", "reason": "router JSON was malformed", "user_message": ""}


def _normalise_action(decision: dict[str, Any]) -> AgentName:
    action = str(decision.get("action", "")).strip().lower().replace('"', "").replace("'", "")
    if action in VALID_ACTIONS:
        return action  # type: ignore[return-value]
    return "reply"


def _last_user_message(state: OrchestratorState) -> str:
    for m in reversed(state.get("messages", [])):
        if isinstance(m, HumanMessage):
            return m.content if isinstance(m.content, str) else str(m.content)
    return ""


# ---------- Nodes ----------


def router_node(state: OrchestratorState) -> dict[str, Any]:
    """Run the supervisor LLM and produce a typed decision."""
    user_msg = _last_user_message(state)
    role = state.get("user_role", "student")
    hop = int(state.get("hop_count", 0)) + 1

    if hop > SETTINGS.supervisor_hops_max:
        log.warning("Supervisor hop cap reached (%s) — forcing reply.", hop)
        return {
            "decision": {
                "action": "reply",
                "reason": "hop cap reached",
                "user_message": user_msg,
            },
            "current_agent": "reply",
            "hop_count": hop,
            "messages": [
                AIMessage(
                    content=(
                        "I've thought this through more than once but couldn't reach a "
                        "confident plan. Could you rephrase or add a bit more detail?"
                    )
                )
            ],
        }

    llm = create_llm("supervisor", temperature=0)
    response = llm.invoke(
        [
            SystemMessage(content=ROUTER_PROMPT),
            HumanMessage(content=f"User role: {role}\n\nUser message:\n{user_msg}"),
        ]
    )
    decision = _safe_parse_decision(response.content if isinstance(response.content, str) else "")
    action = _normalise_action(decision)

    log.info("Router decision: action=%s reason=%s", action, decision.get("reason"))

    update: dict[str, Any] = {
        "decision": {**decision, "action": action},
        "current_agent": action,
        "hop_count": hop,
    }

    # If the supervisor decides to reply directly, populate the response message
    # so we don't need a separate node.
    if action == "reply":
        update["messages"] = [
            AIMessage(
                content=(
                    decision.get("user_message")
                    or "How can I help you with SprintUp today?"
                )
            )
        ]
    return update


def _route_after_router(state: OrchestratorState) -> str:
    return state.get("current_agent", "reply")


# ---------- Sub-agent node factories ----------


def _make_subagent_node(name: AgentName, factory):
    """Wrap a sub-agent so it conforms to the orchestrator state shape.

    The inner agent is constructed *lazily* on first invocation so that
    importing the orchestrator (and starting the API) does not require
    an OPENAI_API_KEY.
    """
    cached_agent: list[Any] = []

    def node(state: OrchestratorState) -> dict[str, Any]:
        if not cached_agent:
            cached_agent.append(factory())
        agent = cached_agent[0]
        result = agent.invoke({"messages": state["messages"]})
        new_messages = result.get("messages", [])
        # We only want the *new* assistant messages produced by the sub-agent.
        original_count = len(state.get("messages", []))
        delta = new_messages[original_count:] if len(new_messages) > original_count else new_messages
        return {"messages": delta, "current_agent": name}

    return node


# ---------- Build graph ----------


def create_orchestrator():
    """Build and compile the orchestrator LangGraph graph."""
    g: StateGraph = StateGraph(OrchestratorState)

    g.add_node("router", router_node)
    g.add_node("activity_agent", _make_subagent_node("activity_agent", create_activity_agent))
    g.add_node("activity_mcp_agent", _make_subagent_node("activity_mcp_agent", create_activity_mcp_agent))
    g.add_node("teacher_agent", _make_subagent_node("teacher_agent", create_teacher_agent))
    g.add_node("student_agent", _make_subagent_node("student_agent", create_student_agent))
    g.add_node("admin_agent", _make_subagent_node("admin_agent", create_admin_agent))

    g.add_edge(START, "router")

    g.add_conditional_edges(
        "router",
        _route_after_router,
        {
            "activity_agent": "activity_agent",
            "activity_mcp_agent": "activity_mcp_agent",
            "teacher_agent": "teacher_agent",
            "student_agent": "student_agent",
            "admin_agent": "admin_agent",
            "reply": END,
        },
    )

    for sub in (
        "activity_agent",
        "activity_mcp_agent",
        "teacher_agent",
        "student_agent",
        "admin_agent",
    ):
        g.add_edge(sub, END)

    return g.compile()
