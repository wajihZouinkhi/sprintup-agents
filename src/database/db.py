"""SQLite persistence layer (SQLAlchemy 2.x async).

Default DB lives at ``./sprintup.db`` (override via ``DATABASE_URL``).

Tables:
    syllabuses, units, activities      — curriculum hierarchy
    students, submissions, progress    — student data
    agent_runs, agent_run_events       — observability (FINAL_MPFE pattern)
"""

from __future__ import annotations

import json
import uuid
from collections.abc import AsyncIterator
from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    select,
)
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase, relationship

from src.config import SETTINGS


def _new_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:12]}"


class Base(DeclarativeBase):
    pass


class SyllabusRow(Base):
    __tablename__ = "syllabuses"

    id = Column(String, primary_key=True, default=lambda: _new_id("syl"))
    title = Column(String, nullable=False)
    subject = Column(String, nullable=False)
    description = Column(Text, default="")
    audience = Column(JSON, default=dict)
    duration_hours = Column(Integer)
    target_outcome = Column(Text)
    constraints = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)

    units = relationship(
        "UnitRow",
        back_populates="syllabus",
        cascade="all, delete-orphan",
        order_by="UnitRow.order_index",
    )


class UnitRow(Base):
    __tablename__ = "units"

    id = Column(String, primary_key=True, default=lambda: _new_id("unit"))
    syllabus_id = Column(String, ForeignKey("syllabuses.id"), nullable=False)
    title = Column(String, nullable=False)
    description = Column(Text, default="")
    order_index = Column(Integer, default=0)
    learning_objectives = Column(JSON, default=list)
    prerequisites = Column(JSON, default=list)

    syllabus = relationship("SyllabusRow", back_populates="units")
    activities = relationship(
        "ActivityRow",
        back_populates="unit",
        cascade="all, delete-orphan",
    )


class ActivityRow(Base):
    __tablename__ = "activities"

    id = Column(String, primary_key=True, default=lambda: _new_id("act"))
    unit_id = Column(String, ForeignKey("units.id"), nullable=False)
    title = Column(String, nullable=False)
    description = Column(Text, default="")
    activity_type = Column(String, nullable=False)
    content = Column(Text, default="")
    difficulty = Column(Integer, default=3)
    duration_min = Column(Integer)
    bloom_level = Column(String)
    learning_objectives = Column(JSON, default=list)
    prerequisites = Column(JSON, default=list)
    key_terms = Column(JSON, default=list)
    mcqs = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    unit = relationship("UnitRow", back_populates="activities")


class StudentRow(Base):
    __tablename__ = "students"

    id = Column(String, primary_key=True, default=lambda: _new_id("stu"))
    name = Column(String, nullable=False)
    email = Column(String, unique=True)
    grade = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)


class SubmissionRow(Base):
    __tablename__ = "submissions"

    id = Column(String, primary_key=True, default=lambda: _new_id("sub"))
    student_id = Column(String, ForeignKey("students.id"), nullable=False)
    activity_id = Column(String, ForeignKey("activities.id"), nullable=False)
    content = Column(Text, default="")
    score = Column(Integer)
    feedback = Column(Text)
    submitted_at = Column(DateTime, default=datetime.utcnow)
    reviewed_at = Column(DateTime)


class ProgressRow(Base):
    __tablename__ = "progress"

    id = Column(String, primary_key=True, default=lambda: _new_id("prog"))
    student_id = Column(String, ForeignKey("students.id"), nullable=False)
    syllabus_id = Column(String, ForeignKey("syllabuses.id"), nullable=False)
    completed_activities = Column(JSON, default=list)
    scores = Column(JSON, default=dict)
    current_unit = Column(String)
    weak_areas = Column(JSON, default=list)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class AgentRunRow(Base):
    """Observability: one row per orchestrator run.

    Mirrors the FINAL_MPFE ``agent_runs`` table.
    """

    __tablename__ = "agent_runs"

    id = Column(String, primary_key=True, default=lambda: _new_id("run"))
    session_id = Column(String, nullable=False, index=True)
    agent = Column(String, nullable=False)
    status = Column(String, default="running")
    user_role = Column(String, default="student")
    user_message = Column(Text)
    error = Column(Text)
    started_at = Column(DateTime, default=datetime.utcnow)
    finished_at = Column(DateTime)


class AgentRunEventRow(Base):
    __tablename__ = "agent_run_events"

    id = Column(String, primary_key=True, default=lambda: _new_id("evt"))
    run_id = Column(String, ForeignKey("agent_runs.id"), nullable=False, index=True)
    kind = Column(String, nullable=False)
    data = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)


# ---------- Engine factory ----------

_engine = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


def _make_engine():
    global _engine, _session_factory
    if _engine is None:
        _engine = create_async_engine(SETTINGS.database_url, future=True, echo=False)
        _session_factory = async_sessionmaker(_engine, expire_on_commit=False)
    return _engine, _session_factory


async def init_db() -> None:
    """Create tables if they don't exist. Idempotent."""
    engine, _ = _make_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_session() -> AsyncIterator[AsyncSession]:
    """FastAPI dependency-style session."""
    _, factory = _make_engine()
    assert factory is not None
    async with factory() as session:
        yield session


# ---------- Helpers used by MCP servers ----------


def _row_to_activity_dict(row: ActivityRow) -> dict[str, Any]:
    return {
        "id": row.id,
        "unit_id": row.unit_id,
        "title": row.title,
        "description": row.description,
        "activity_type": row.activity_type,
        "content": row.content,
        "difficulty": row.difficulty,
        "duration_min": row.duration_min,
        "bloom_level": row.bloom_level,
        "learning_objectives": row.learning_objectives or [],
        "prerequisites": row.prerequisites or [],
        "key_terms": row.key_terms or [],
        "mcqs": row.mcqs or [],
    }


def _row_to_unit_dict(row: UnitRow, include_activities: bool = False) -> dict[str, Any]:
    out: dict[str, Any] = {
        "id": row.id,
        "syllabus_id": row.syllabus_id,
        "title": row.title,
        "description": row.description,
        "order": row.order_index,
        "learning_objectives": row.learning_objectives or [],
        "prerequisites": row.prerequisites or [],
    }
    if include_activities:
        out["activities"] = [_row_to_activity_dict(a) for a in row.activities]
    return out


def _row_to_syllabus_dict(row: SyllabusRow, include_units: bool = False) -> dict[str, Any]:
    out: dict[str, Any] = {
        "id": row.id,
        "title": row.title,
        "subject": row.subject,
        "description": row.description,
        "audience": row.audience or {},
        "duration_hours": row.duration_hours,
        "target_outcome": row.target_outcome,
        "constraints": row.constraints or [],
    }
    if include_units:
        out["units"] = [_row_to_unit_dict(u, include_activities=True) for u in row.units]
    return out


# ---------- Sync-style helpers for MCP server (creates a fresh session each call) ----------


async def list_syllabuses_dicts() -> list[dict[str, Any]]:
    _, factory = _make_engine()
    assert factory is not None
    async with factory() as s:
        rows = (await s.execute(select(SyllabusRow))).scalars().all()
        return [
            {"id": r.id, "title": r.title, "subject": r.subject, "description": r.description}
            for r in rows
        ]


async def get_syllabus_dict(syllabus_id: str) -> dict[str, Any] | None:
    _, factory = _make_engine()
    assert factory is not None
    async with factory() as s:
        row = (
            (await s.execute(select(SyllabusRow).where(SyllabusRow.id == syllabus_id)))
            .scalars()
            .first()
        )
        if row is None:
            return None
        # eager-load units + activities
        units = (
            (await s.execute(select(UnitRow).where(UnitRow.syllabus_id == syllabus_id)))
            .scalars()
            .all()
        )
        unit_dicts = []
        for u in units:
            acts = (
                (await s.execute(select(ActivityRow).where(ActivityRow.unit_id == u.id)))
                .scalars()
                .all()
            )
            ud = {
                "id": u.id,
                "syllabus_id": u.syllabus_id,
                "title": u.title,
                "description": u.description,
                "order": u.order_index,
                "learning_objectives": u.learning_objectives or [],
                "prerequisites": u.prerequisites or [],
                "activities": [_row_to_activity_dict(a) for a in acts],
            }
            unit_dicts.append(ud)
        return {
            "id": row.id,
            "title": row.title,
            "subject": row.subject,
            "description": row.description,
            "audience": row.audience or {},
            "duration_hours": row.duration_hours,
            "target_outcome": row.target_outcome,
            "constraints": row.constraints or [],
            "units": unit_dicts,
        }


async def list_units_dicts(syllabus_id: str) -> list[dict[str, Any]]:
    _, factory = _make_engine()
    assert factory is not None
    async with factory() as s:
        rows = (
            (await s.execute(select(UnitRow).where(UnitRow.syllabus_id == syllabus_id)))
            .scalars()
            .all()
        )
        return [_row_to_unit_dict(r, include_activities=False) for r in rows]


async def list_activities_dicts(unit_id: str) -> list[dict[str, Any]]:
    _, factory = _make_engine()
    assert factory is not None
    async with factory() as s:
        rows = (
            (await s.execute(select(ActivityRow).where(ActivityRow.unit_id == unit_id)))
            .scalars()
            .all()
        )
        # Lightweight metadata only — avoids dragging full lesson bodies into agent context.
        return [
            {
                "id": r.id,
                "unit_id": r.unit_id,
                "title": r.title,
                "activity_type": r.activity_type,
                "difficulty": r.difficulty,
                "learning_objectives": r.learning_objectives or [],
            }
            for r in rows
        ]


async def get_activity_dict(activity_id: str) -> dict[str, Any] | None:
    _, factory = _make_engine()
    assert factory is not None
    async with factory() as s:
        row = (
            (await s.execute(select(ActivityRow).where(ActivityRow.id == activity_id)))
            .scalars()
            .first()
        )
        return _row_to_activity_dict(row) if row else None


async def search_activities_dicts(query: str, limit: int = 10) -> list[dict[str, Any]]:
    """Cheap LIKE-based search. Heavy semantic search lives in :mod:`src.tools.vector_search`."""
    _, factory = _make_engine()
    assert factory is not None
    q = f"%{query.lower()}%"
    async with factory() as s:
        rows = (
            (
                await s.execute(
                    select(ActivityRow).where(ActivityRow.title.ilike(q)).limit(limit)
                )
            )
            .scalars()
            .all()
        )
        return [_row_to_activity_dict(r) for r in rows]


async def create_activity_row(
    *,
    unit_id: str,
    title: str,
    activity_type: str,
    content: str,
    description: str = "",
    difficulty: int = 3,
    duration_min: int | None = None,
    bloom_level: str | None = None,
    learning_objectives: list[str] | None = None,
    prerequisites: list[str] | None = None,
    key_terms: list[str] | None = None,
    mcqs: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    _, factory = _make_engine()
    assert factory is not None
    async with factory() as s:
        row = ActivityRow(
            unit_id=unit_id,
            title=title,
            description=description,
            activity_type=activity_type,
            content=content,
            difficulty=difficulty,
            duration_min=duration_min,
            bloom_level=bloom_level,
            learning_objectives=learning_objectives or [],
            prerequisites=prerequisites or [],
            key_terms=key_terms or [],
            mcqs=mcqs or [],
        )
        s.add(row)
        await s.commit()
        await s.refresh(row)
        return _row_to_activity_dict(row)


async def create_unit_row(
    *,
    syllabus_id: str,
    title: str,
    description: str = "",
    order_index: int = 0,
    learning_objectives: list[str] | None = None,
    prerequisites: list[str] | None = None,
) -> dict[str, Any]:
    _, factory = _make_engine()
    assert factory is not None
    async with factory() as s:
        row = UnitRow(
            syllabus_id=syllabus_id,
            title=title,
            description=description,
            order_index=order_index,
            learning_objectives=learning_objectives or [],
            prerequisites=prerequisites or [],
        )
        s.add(row)
        await s.commit()
        await s.refresh(row)
        return _row_to_unit_dict(row, include_activities=False)


async def create_syllabus_row(
    *,
    title: str,
    subject: str,
    description: str = "",
    audience: dict[str, Any] | None = None,
    duration_hours: int | None = None,
    target_outcome: str | None = None,
    constraints: list[str] | None = None,
) -> dict[str, Any]:
    _, factory = _make_engine()
    assert factory is not None
    async with factory() as s:
        row = SyllabusRow(
            title=title,
            subject=subject,
            description=description,
            audience=audience or {},
            duration_hours=duration_hours,
            target_outcome=target_outcome,
            constraints=constraints or [],
        )
        s.add(row)
        await s.commit()
        await s.refresh(row)
        return _row_to_syllabus_dict(row, include_units=False)


# ---------- Agent run observability ----------


async def start_agent_run(
    *, session_id: str, agent: str, user_role: str, user_message: str
) -> str:
    _, factory = _make_engine()
    assert factory is not None
    async with factory() as s:
        row = AgentRunRow(
            session_id=session_id,
            agent=agent,
            user_role=user_role,
            user_message=user_message,
            status="running",
        )
        s.add(row)
        await s.commit()
        await s.refresh(row)
        return row.id


async def finish_agent_run(*, run_id: str, status: str = "ok", error: str | None = None) -> None:
    _, factory = _make_engine()
    assert factory is not None
    async with factory() as s:
        row = (
            (await s.execute(select(AgentRunRow).where(AgentRunRow.id == run_id)))
            .scalars()
            .first()
        )
        if row:
            row.status = status
            row.error = error
            row.finished_at = datetime.utcnow()
            await s.commit()


async def log_event(*, run_id: str, kind: str, data: dict[str, Any]) -> None:
    _, factory = _make_engine()
    assert factory is not None
    async with factory() as s:
        s.add(AgentRunEventRow(run_id=run_id, kind=kind, data=data))
        await s.commit()


# Convenience for callers that prefer JSON strings.
def to_json(obj: Any) -> str:
    return json.dumps(obj, indent=2, default=str)
