"""Analytics MCP tools — wraps the analytics server functions in-process."""

from __future__ import annotations

from langchain_core.tools import tool
from sqlalchemy import func, select

from src.database.db import (
    ActivityRow,
    StudentRow,
    SubmissionRow,
    SyllabusRow,
    UnitRow,
    _make_engine,
    to_json,
)


@tool
async def mcp_get_enrollment_report() -> str:
    """[MCP analytics] Total students and syllabuses on the platform."""
    _, factory = _make_engine()
    assert factory is not None
    async with factory() as s:
        return to_json(
            {
                "total_students": (await s.execute(select(func.count(StudentRow.id)))).scalar() or 0,
                "total_syllabuses": (await s.execute(select(func.count(SyllabusRow.id)))).scalar() or 0,
            }
        )


@tool
async def mcp_get_completion_report() -> str:
    """[MCP analytics] Submission counts and average score across the platform."""
    _, factory = _make_engine()
    assert factory is not None
    async with factory() as s:
        avg = (await s.execute(select(func.avg(SubmissionRow.score)))).scalar()
        return to_json(
            {
                "total_submissions": (await s.execute(select(func.count(SubmissionRow.id)))).scalar() or 0,
                "graded_submissions": (
                    await s.execute(
                        select(func.count(SubmissionRow.id)).where(SubmissionRow.score.is_not(None))
                    )
                ).scalar()
                or 0,
                "average_score": float(avg) if avg is not None else None,
            }
        )


@tool
async def mcp_get_content_report() -> str:
    """[MCP analytics] Counts of syllabuses, units, and activities."""
    _, factory = _make_engine()
    assert factory is not None
    async with factory() as s:
        return to_json(
            {
                "total_syllabuses": (await s.execute(select(func.count(SyllabusRow.id)))).scalar() or 0,
                "total_units": (await s.execute(select(func.count(UnitRow.id)))).scalar() or 0,
                "total_activities": (await s.execute(select(func.count(ActivityRow.id)))).scalar() or 0,
            }
        )


@tool
async def mcp_get_user_stats(role: str = "all") -> str:
    """[MCP analytics] User-role breakdown — currently students only."""
    _, factory = _make_engine()
    assert factory is not None
    async with factory() as s:
        students = (await s.execute(select(func.count(StudentRow.id)))).scalar() or 0
    return to_json(
        {
            "students": students,
            "teachers": 0,
            "admins": 0,
            "role_filter": role,
        }
    )
