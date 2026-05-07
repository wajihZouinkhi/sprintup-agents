"""SprintUp domain models — single source of truth for data shapes.

Mirrors the FINAL_MPFE ``packages/shared`` pattern: define schemas once,
reuse across agents, MCP servers and API.
"""

from src.models.curriculum import (
    MCQ,
    Activity,
    ActivityDraft,
    ActivityType,
    Audience,
    BloomLevel,
    GradeLevel,
    Syllabus,
    Unit,
)
from src.models.users import (
    StudentProgress,
    Submission,
    User,
    UserRole,
)

__all__ = [
    "Activity",
    "ActivityDraft",
    "ActivityType",
    "Audience",
    "BloomLevel",
    "GradeLevel",
    "MCQ",
    "StudentProgress",
    "Submission",
    "Syllabus",
    "Unit",
    "User",
    "UserRole",
]
