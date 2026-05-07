"""SprintUp Analytics MCP server.

Aggregates platform metrics for the Admin Assistant.
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import TextContent, Tool
from sqlalchemy import func, select

from src.config import SETTINGS
from src.database.db import (
    ActivityRow,
    StudentRow,
    SubmissionRow,
    SyllabusRow,
    UnitRow,
    _make_engine,
    init_db,
    to_json,
)

log = logging.getLogger(__name__)

server: Server = Server("sprintup-analytics")


async def _enrollment_report() -> dict[str, Any]:
    _, factory = _make_engine()
    assert factory is not None
    async with factory() as s:
        total_students = (await s.execute(select(func.count(StudentRow.id)))).scalar() or 0
        total_syllabuses = (await s.execute(select(func.count(SyllabusRow.id)))).scalar() or 0
        return {
            "total_students": total_students,
            "total_syllabuses": total_syllabuses,
        }


async def _completion_report() -> dict[str, Any]:
    _, factory = _make_engine()
    assert factory is not None
    async with factory() as s:
        total_submissions = (await s.execute(select(func.count(SubmissionRow.id)))).scalar() or 0
        avg_score = (
            await s.execute(select(func.avg(SubmissionRow.score)))
        ).scalar()
        graded = (
            await s.execute(
                select(func.count(SubmissionRow.id)).where(SubmissionRow.score.is_not(None))
            )
        ).scalar() or 0
        return {
            "total_submissions": total_submissions,
            "graded_submissions": graded,
            "average_score": float(avg_score) if avg_score is not None else None,
        }


async def _content_report() -> dict[str, Any]:
    _, factory = _make_engine()
    assert factory is not None
    async with factory() as s:
        return {
            "total_syllabuses": (await s.execute(select(func.count(SyllabusRow.id)))).scalar() or 0,
            "total_units": (await s.execute(select(func.count(UnitRow.id)))).scalar() or 0,
            "total_activities": (await s.execute(select(func.count(ActivityRow.id)))).scalar() or 0,
        }


async def _user_stats(role: str) -> dict[str, Any]:
    # We only persist students; other roles are stub-counted for the admin agent.
    _, factory = _make_engine()
    assert factory is not None
    async with factory() as s:
        students = (await s.execute(select(func.count(StudentRow.id)))).scalar() or 0
    return {
        "students": students,
        "teachers": 0,  # extend StudentRow into a Users table when SprintUp grows.
        "admins": 0,
        "role_filter": role,
    }


@server.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="get_enrollment_report",
            description="Total students and syllabuses on the platform.",
            inputSchema={"type": "object", "properties": {}},
        ),
        Tool(
            name="get_completion_report",
            description="Submission counts and average score across the platform.",
            inputSchema={"type": "object", "properties": {}},
        ),
        Tool(
            name="get_content_report",
            description="Counts of syllabuses, units, and activities — content footprint.",
            inputSchema={"type": "object", "properties": {}},
        ),
        Tool(
            name="get_user_stats",
            description="User-role breakdown (teacher | student | admin | all).",
            inputSchema={
                "type": "object",
                "properties": {"role": {"type": "string", "default": "all"}},
            },
        ),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
    if name == "get_enrollment_report":
        return [TextContent(type="text", text=to_json(await _enrollment_report()))]
    if name == "get_completion_report":
        return [TextContent(type="text", text=to_json(await _completion_report()))]
    if name == "get_content_report":
        return [TextContent(type="text", text=to_json(await _content_report()))]
    if name == "get_user_stats":
        return [TextContent(type="text", text=to_json(await _user_stats(arguments.get("role", "all"))))]
    return [TextContent(type="text", text=json.dumps({"error": f"Unknown tool: {name}"}))]


async def _run_stdio() -> None:
    await init_db()
    async with stdio_server() as (read, write):
        await server.run(read, write, server.create_initialization_options())


def main() -> None:
    logging.basicConfig(level=SETTINGS.log_level)
    asyncio.run(_run_stdio())


if __name__ == "__main__":
    main()
