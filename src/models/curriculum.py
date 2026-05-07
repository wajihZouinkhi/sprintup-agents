"""Curriculum domain models (Pydantic).

Hierarchy (mirrors FINAL_MPFE):
    Syllabus -> Unit -> Activity

These models are shared between agents, MCP servers and the API layer
to eliminate schema drift (single source of truth, equivalent to MPFE's
``packages/shared`` Zod package).
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class ActivityType(str, Enum):
    COURSE = "course"
    QUESTION = "question"
    EXERCISE = "exercise"
    QUIZ = "quiz"


class BloomLevel(str, Enum):
    REMEMBER = "remember"
    UNDERSTAND = "understand"
    APPLY = "apply"
    ANALYZE = "analyze"
    EVALUATE = "evaluate"
    CREATE = "create"


class GradeLevel(str, Enum):
    PRIMARY = "primary"
    MIDDLE = "middle"
    HIGH = "high"
    UNIVERSITY = "university"
    PROFESSIONAL = "professional"


class MCQ(BaseModel):
    """Multiple-choice question shape used by quizzes."""

    question: str
    options: list[str] = Field(min_length=2, max_length=8)
    correct_index: int = Field(ge=0)
    explanation: str | None = None


class Activity(BaseModel):
    id: str | None = None
    unit_id: str
    title: str
    description: str = ""
    activity_type: ActivityType
    content: str
    difficulty: int = Field(ge=1, le=5, default=3)
    duration_min: int | None = Field(default=None, ge=1, le=600)
    bloom_level: BloomLevel | None = None
    learning_objectives: list[str] = Field(default_factory=list)
    prerequisites: list[str] = Field(default_factory=list)
    key_terms: list[str] = Field(default_factory=list)
    mcqs: list[MCQ] = Field(default_factory=list)
    created_at: datetime | None = None
    updated_at: datetime | None = None


class Unit(BaseModel):
    id: str | None = None
    syllabus_id: str
    title: str
    description: str = ""
    order: int = 0
    learning_objectives: list[str] = Field(default_factory=list)
    prerequisites: list[str] = Field(default_factory=list)
    activities: list[Activity] = Field(default_factory=list)


class Audience(BaseModel):
    grade_level: GradeLevel
    prior_knowledge: list[str] = Field(default_factory=list)
    language: str = "en"


class Syllabus(BaseModel):
    id: str | None = None
    title: str
    subject: str
    description: str = ""
    audience: Audience | None = None
    duration_hours: float | None = None
    target_outcome: str | None = None
    constraints: list[str] = Field(default_factory=list)
    units: list[Unit] = Field(default_factory=list)


class ActivityDraft(BaseModel):
    """Input shape for activity-generation agents.

    Encodes the FINAL_MPFE "golden five" task-dispatch contract:
    1. topic/project framing  (topic, syllabus_id, unit_id)
    2. audience profile        (audience or grade_level)
    3. where to read           (syllabus_id, unit_id)
    4. where to write          (unit_id)
    5. specific constraints    (constraints, num_activities, difficulty, ...)
    """

    topic: str
    syllabus_id: str | None = None
    unit_id: str | None = None
    grade_level: GradeLevel | None = None
    audience: Audience | None = None
    activity_type: ActivityType = ActivityType.EXERCISE
    num_activities: int = Field(default=1, ge=1, le=10)
    difficulty: int = Field(default=3, ge=1, le=5)
    constraints: list[str] = Field(default_factory=list)
    learning_objectives: list[str] = Field(default_factory=list)
    language: str = "en"
