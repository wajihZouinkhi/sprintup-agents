"""User domain models."""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class UserRole(str, Enum):
    STUDENT = "student"
    TEACHER = "teacher"
    ADMIN = "admin"


class User(BaseModel):
    id: str | None = None
    email: str
    name: str
    role: UserRole
    created_at: datetime | None = None


class StudentProgress(BaseModel):
    student_id: str
    syllabus_id: str
    completed_activities: list[str] = Field(default_factory=list)
    scores: dict[str, int] = Field(default_factory=dict)
    current_unit: str | None = None
    avg_score: float | None = None
    weak_areas: list[str] = Field(default_factory=list)


class Submission(BaseModel):
    id: str | None = None
    student_id: str
    activity_id: str
    content: str
    score: int | None = Field(default=None, ge=0, le=100)
    feedback: str | None = None
    submitted_at: datetime | None = None
    reviewed_at: datetime | None = None
