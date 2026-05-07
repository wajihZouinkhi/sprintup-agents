"""SprintUp Curriculum MCP server.

Exposes the syllabus -> unit -> activity hierarchy as MCP tools.
Adopts the FINAL_MPFE design: separate read/write tools, lightweight
metadata in list calls, fail-fast on missing credentials, dual transport.

Run locally over stdio::

    poetry run python -m src.mcp_servers.curriculum_server

Run as an HTTP service (production)::

    MCP_TRANSPORT=streamable-http poetry run python -m src.mcp_servers.curriculum_server
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import TextContent, Tool

from src.config import SETTINGS
from src.database.db import (
    create_activity_row,
    create_syllabus_row,
    create_unit_row,
    get_activity_dict,
    get_syllabus_dict,
    init_db,
    list_activities_dicts,
    list_syllabuses_dicts,
    list_units_dicts,
    search_activities_dicts,
    to_json,
)
from src.tools.vector_search import find_similar_activities, index_activity

log = logging.getLogger(__name__)

server: Server = Server("sprintup-curriculum")


@server.list_tools()
async def list_tools() -> list[Tool]:
    return [
        # ---- READ ----
        Tool(
            name="list_syllabuses",
            description="List all syllabuses (id, title, subject). Lightweight metadata only.",
            inputSchema={"type": "object", "properties": {}},
        ),
        Tool(
            name="get_syllabus",
            description="Get a syllabus including its units and activities (full hierarchy).",
            inputSchema={
                "type": "object",
                "properties": {"syllabus_id": {"type": "string"}},
                "required": ["syllabus_id"],
            },
        ),
        Tool(
            name="list_units",
            description="List units in a syllabus (id + title + order). No activity bodies.",
            inputSchema={
                "type": "object",
                "properties": {"syllabus_id": {"type": "string"}},
                "required": ["syllabus_id"],
            },
        ),
        Tool(
            name="list_activities",
            description=(
                "List activities in a unit. Returns lightweight metadata "
                "(id, title, type, difficulty, objectives) — NOT full content."
            ),
            inputSchema={
                "type": "object",
                "properties": {"unit_id": {"type": "string"}},
                "required": ["unit_id"],
            },
        ),
        Tool(
            name="get_activity",
            description="Read the full body of one activity (content + MCQs).",
            inputSchema={
                "type": "object",
                "properties": {"activity_id": {"type": "string"}},
                "required": ["activity_id"],
            },
        ),
        Tool(
            name="search_activities",
            description=(
                "Search activities by title (LIKE). Use BEFORE creating to avoid duplicates."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "limit": {"type": "integer", "default": 10},
                },
                "required": ["query"],
            },
        ),
        Tool(
            name="find_similar_activities",
            description=(
                "Semantic search via embeddings. Returns activities whose meaning is close "
                "to the query. Use this for duplicate detection before creating new content."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "k": {"type": "integer", "default": 5},
                },
                "required": ["query"],
            },
        ),
        # ---- WRITE ----
        Tool(
            name="create_syllabus",
            description=(
                "Create a new syllabus. Caller MUST first call list_syllabuses() to "
                "avoid creating duplicates (idempotency is the agent's job)."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "subject": {"type": "string"},
                    "description": {"type": "string"},
                    "duration_hours": {"type": "integer"},
                    "target_outcome": {"type": "string"},
                },
                "required": ["title", "subject"],
            },
        ),
        Tool(
            name="create_unit",
            description=(
                "Create a unit in a syllabus. Caller MUST first call list_units(syllabus_id) "
                "to avoid duplicates."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "syllabus_id": {"type": "string"},
                    "title": {"type": "string"},
                    "description": {"type": "string"},
                    "order_index": {"type": "integer"},
                    "learning_objectives": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["syllabus_id", "title"],
            },
        ),
        Tool(
            name="create_activity",
            description=(
                "Create an activity in a unit. Caller MUST first call list_activities(unit_id) "
                "AND find_similar_activities(...) to avoid duplicates."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "unit_id": {"type": "string"},
                    "title": {"type": "string"},
                    "activity_type": {
                        "type": "string",
                        "enum": ["course", "question", "exercise", "quiz"],
                    },
                    "content": {"type": "string"},
                    "description": {"type": "string"},
                    "difficulty": {"type": "integer", "minimum": 1, "maximum": 5},
                    "duration_min": {"type": "integer"},
                    "bloom_level": {"type": "string"},
                    "learning_objectives": {"type": "array", "items": {"type": "string"}},
                    "prerequisites": {"type": "array", "items": {"type": "string"}},
                    "key_terms": {"type": "array", "items": {"type": "string"}},
                    "mcqs": {"type": "array"},
                },
                "required": ["unit_id", "title", "activity_type", "content"],
            },
        ),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
    if name == "list_syllabuses":
        return [TextContent(type="text", text=to_json(await list_syllabuses_dicts()))]

    if name == "get_syllabus":
        syl = await get_syllabus_dict(arguments["syllabus_id"])
        return [TextContent(type="text", text=to_json(syl) if syl else "null")]

    if name == "list_units":
        return [TextContent(type="text", text=to_json(await list_units_dicts(arguments["syllabus_id"])))]

    if name == "list_activities":
        return [TextContent(type="text", text=to_json(await list_activities_dicts(arguments["unit_id"])))]

    if name == "get_activity":
        a = await get_activity_dict(arguments["activity_id"])
        return [TextContent(type="text", text=to_json(a) if a else "null")]

    if name == "search_activities":
        return [
            TextContent(
                type="text",
                text=to_json(
                    await search_activities_dicts(arguments["query"], arguments.get("limit", 10))
                ),
            )
        ]

    if name == "find_similar_activities":
        results = find_similar_activities(arguments["query"], k=arguments.get("k", 5))
        return [TextContent(type="text", text=to_json(results))]

    if name == "create_syllabus":
        row = await create_syllabus_row(
            title=arguments["title"],
            subject=arguments["subject"],
            description=arguments.get("description", ""),
            duration_hours=arguments.get("duration_hours"),
            target_outcome=arguments.get("target_outcome"),
        )
        return [TextContent(type="text", text=to_json(row))]

    if name == "create_unit":
        row = await create_unit_row(
            syllabus_id=arguments["syllabus_id"],
            title=arguments["title"],
            description=arguments.get("description", ""),
            order_index=arguments.get("order_index", 0),
            learning_objectives=arguments.get("learning_objectives") or [],
        )
        return [TextContent(type="text", text=to_json(row))]

    if name == "create_activity":
        row = await create_activity_row(
            unit_id=arguments["unit_id"],
            title=arguments["title"],
            activity_type=arguments["activity_type"],
            content=arguments["content"],
            description=arguments.get("description", ""),
            difficulty=arguments.get("difficulty", 3),
            duration_min=arguments.get("duration_min"),
            bloom_level=arguments.get("bloom_level"),
            learning_objectives=arguments.get("learning_objectives") or [],
            prerequisites=arguments.get("prerequisites") or [],
            key_terms=arguments.get("key_terms") or [],
            mcqs=arguments.get("mcqs") or [],
        )
        # Mirror to vector index so future similarity checks can find it.
        index_activity(
            activity_id=row["id"],
            title=row["title"],
            content=row["content"],
            metadata={
                "title": row["title"],
                "activity_type": row["activity_type"],
                "unit_id": row["unit_id"],
                "difficulty": row["difficulty"],
            },
        )
        return [TextContent(type="text", text=to_json(row))]

    return [TextContent(type="text", text=json.dumps({"error": f"Unknown tool: {name}"}))]


async def _run_stdio() -> None:
    await init_db()
    async with stdio_server() as (read, write):
        await server.run(read, write, server.create_initialization_options())


async def _run_http() -> None:
    """HTTP transport using FastMCP's streamable-http when available."""
    try:
        from mcp.server.fastmcp import FastMCP  # type: ignore[import-not-found]
    except ImportError:  # pragma: no cover - depends on mcp version
        log.error("FastMCP is not available in this mcp version. Falling back to stdio.")
        await _run_stdio()
        return

    fast = FastMCP("sprintup-curriculum", host="0.0.0.0", port=SETTINGS.mcp_http_port)
    # Re-register tools using the FastMCP decorator API.
    @fast.tool()
    async def list_syllabuses() -> str:
        return to_json(await list_syllabuses_dicts())

    @fast.tool()
    async def get_syllabus(syllabus_id: str) -> str:
        s = await get_syllabus_dict(syllabus_id)
        return to_json(s) if s else "null"

    @fast.tool()
    async def list_units(syllabus_id: str) -> str:
        return to_json(await list_units_dicts(syllabus_id))

    @fast.tool()
    async def list_activities(unit_id: str) -> str:
        return to_json(await list_activities_dicts(unit_id))

    @fast.tool()
    async def get_activity(activity_id: str) -> str:
        a = await get_activity_dict(activity_id)
        return to_json(a) if a else "null"

    @fast.tool()
    async def search_activities(query: str, limit: int = 10) -> str:
        return to_json(await search_activities_dicts(query, limit))

    @fast.tool()
    async def find_similar(query: str, k: int = 5) -> str:
        return to_json(find_similar_activities(query, k=k))

    await init_db()
    fast.run(transport="streamable-http")


def main() -> None:
    logging.basicConfig(level=SETTINGS.log_level)
    transport = SETTINGS.mcp_transport
    if transport in {"streamable-http", "http", "sse"}:
        asyncio.run(_run_http())
    else:
        asyncio.run(_run_stdio())


if __name__ == "__main__":
    main()
