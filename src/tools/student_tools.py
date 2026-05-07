"""Student-data MCP tools — submissions, progress, feedback."""

from __future__ import annotations

from datetime import datetime

from langchain_core.tools import tool
from sqlalchemy import select

from src.database.db import (
    ProgressRow,
    StudentRow,
    SubmissionRow,
    _make_engine,
    to_json,
)


@tool
async def mcp_list_students() -> str:
    """[MCP student-data] List students (id, name, email, grade)."""
    _, factory = _make_engine()
    assert factory is not None
    async with factory() as s:
        rows = (await s.execute(select(StudentRow))).scalars().all()
        return to_json([{"id": r.id, "name": r.name, "email": r.email, "grade": r.grade} for r in rows])


@tool
async def mcp_get_student_progress(student_id: str, syllabus_id: str = "") -> str:
    """[MCP student-data] Get a student's progress, optionally scoped to a syllabus."""
    _, factory = _make_engine()
    assert factory is not None
    async with factory() as s:
        q = select(ProgressRow).where(ProgressRow.student_id == student_id)
        if syllabus_id:
            q = q.where(ProgressRow.syllabus_id == syllabus_id)
        rows = (await s.execute(q)).scalars().all()
        return to_json(
            [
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
        )


@tool
async def mcp_get_submissions(student_id: str, activity_id: str = "") -> str:
    """[MCP student-data] Get submissions for a student. Optional ``activity_id`` filter."""
    _, factory = _make_engine()
    assert factory is not None
    async with factory() as s:
        q = select(SubmissionRow).where(SubmissionRow.student_id == student_id)
        if activity_id:
            q = q.where(SubmissionRow.activity_id == activity_id)
        rows = (await s.execute(q)).scalars().all()
        return to_json(
            [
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
        )


@tool
async def mcp_save_feedback(submission_id: str, feedback: str, score: int = -1) -> str:
    """[MCP student-data] Save feedback (and optional score in 0-100; pass -1 to skip)."""
    _, factory = _make_engine()
    assert factory is not None
    async with factory() as s:
        row = (
            (await s.execute(select(SubmissionRow).where(SubmissionRow.id == submission_id)))
            .scalars()
            .first()
        )
        if row is None:
            return to_json({"error": f"Submission {submission_id} not found"})
        row.feedback = feedback
        if score >= 0:
            row.score = score
        row.reviewed_at = datetime.utcnow()
        await s.commit()
        return to_json({"id": row.id, "feedback": row.feedback, "score": row.score})
