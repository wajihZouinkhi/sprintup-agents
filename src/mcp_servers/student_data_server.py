"""SprintUp Student-Data MCP server.

Exposes student progress and submissions as MCP tools. Read tools return
lightweight metadata; write tools (save_feedback, update_score) persist
to SQLite.
"""

from __future__ import annotations

import asyncio
import json
import logging
from datetime import datetime
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import TextContent, Tool
from sqlalchemy import select

from src.config import SETTINGS
from src.database.db import (
    ProgressRow,
    StudentRow,
    SubmissionRow,
    _make_engine,
    init_db,
    to_json,
)

log = logging.getLogger(__name__)

server: Server = Server("sprintup-student-data")


async def _list_students() -> list[dict[str, Any]]:
    _, factory = _make_engine()
    assert factory is not None
    async with factory() as s:
        rows = (await s.execute(select(StudentRow))).scalars().all()
        return [{"id": r.id, "name": r.name, "email": r.email, "grade": r.grade} for r in rows]


async def _get_progress(student_id: str, syllabus_id: str | None) -> list[dict[str, Any]]:
    _, factory = _make_engine()
    assert factory is not None
    async with factory() as s:
        q = select(ProgressRow).where(ProgressRow.student_id == student_id)
        if syllabus_id:
            q = q.where(ProgressRow.syllabus_id == syllabus_id)
        rows = (await s.execute(q)).scalars().all()
        return [
            {
                "student_id": r.student_id,
                "syllabus_id": r.syllabus_id,
                "completed_activities": r.completed_activities or [],
                "scores": r.scores or {},
                "current_unit": r.current_unit,
                "weak_areas": r.weak_areas or [],
            }
            for r in rows
        ]


async def _get_submissions(student_id: str, activity_id: str | None) -> list[dict[str, Any]]:
    _, factory = _make_engine()
    assert factory is not None
    async with factory() as s:
        q = select(SubmissionRow).where(SubmissionRow.student_id == student_id)
        if activity_id:
            q = q.where(SubmissionRow.activity_id == activity_id)
        rows = (await s.execute(q)).scalars().all()
        return [
            {
                "id": r.id,
                "student_id": r.student_id,
                "activity_id": r.activity_id,
                "content": r.content,
                "score": r.score,
                "feedback": r.feedback,
                "submitted_at": str(r.submitted_at) if r.submitted_at else None,
            }
            for r in rows
        ]


async def _save_feedback(submission_id: str, feedback: str, score: int | None) -> dict[str, Any]:
    _, factory = _make_engine()
    assert factory is not None
    async with factory() as s:
        row = (
            (await s.execute(select(SubmissionRow).where(SubmissionRow.id == submission_id)))
            .scalars()
            .first()
        )
        if row is None:
            return {"error": f"Submission {submission_id} not found"}
        row.feedback = feedback
        if score is not None:
            row.score = score
        row.reviewed_at = datetime.utcnow()
        await s.commit()
        return {"id": row.id, "feedback": row.feedback, "score": row.score}


@server.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="list_students",
            description="List all students (lightweight: id, name, email, grade).",
            inputSchema={"type": "object", "properties": {}},
        ),
        Tool(
            name="get_student_progress",
            description="Get progress rows for a student, optionally filtered by syllabus.",
            inputSchema={
                "type": "object",
                "properties": {
                    "student_id": {"type": "string"},
                    "syllabus_id": {"type": "string"},
                },
                "required": ["student_id"],
            },
        ),
        Tool(
            name="get_submissions",
            description="Get submissions for a student, optionally filtered by activity.",
            inputSchema={
                "type": "object",
                "properties": {
                    "student_id": {"type": "string"},
                    "activity_id": {"type": "string"},
                },
                "required": ["student_id"],
            },
        ),
        Tool(
            name="save_feedback",
            description="Save teacher feedback (and optional score) for a submission.",
            inputSchema={
                "type": "object",
                "properties": {
                    "submission_id": {"type": "string"},
                    "feedback": {"type": "string"},
                    "score": {"type": "integer", "minimum": 0, "maximum": 100},
                },
                "required": ["submission_id", "feedback"],
            },
        ),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
    if name == "list_students":
        return [TextContent(type="text", text=to_json(await _list_students()))]
    if name == "get_student_progress":
        return [
            TextContent(
                type="text",
                text=to_json(
                    await _get_progress(arguments["student_id"], arguments.get("syllabus_id"))
                ),
            )
        ]
    if name == "get_submissions":
        return [
            TextContent(
                type="text",
                text=to_json(
                    await _get_submissions(arguments["student_id"], arguments.get("activity_id"))
                ),
            )
        ]
    if name == "save_feedback":
        return [
            TextContent(
                type="text",
                text=to_json(
                    await _save_feedback(
                        arguments["submission_id"],
                        arguments["feedback"],
                        arguments.get("score"),
                    )
                ),
            )
        ]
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
