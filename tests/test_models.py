"""Schema sanity tests — no LLM, no DB, no network."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from src.models import (
    MCQ,
    Activity,
    ActivityDraft,
    ActivityType,
    Audience,
    BloomLevel,
    GradeLevel,
    Syllabus,
    Unit,
    UserRole,
)


def test_activity_minimal_valid():
    a = Activity(
        unit_id="unit-001",
        title="Intro to fractions",
        activity_type=ActivityType.COURSE,
        content="A fraction is...",
    )
    assert a.difficulty == 3
    assert a.activity_type == "course"
    assert a.learning_objectives == []


def test_activity_difficulty_bounds():
    with pytest.raises(ValidationError):
        Activity(
            unit_id="unit-001",
            title="x",
            activity_type=ActivityType.QUIZ,
            content="...",
            difficulty=10,
        )


def test_mcq_correct_index_must_exist():
    mcq = MCQ(question="2+2?", options=["3", "4"], correct_index=1)
    assert mcq.options[mcq.correct_index] == "4"


def test_unit_with_activities_round_trip():
    u = Unit(
        syllabus_id="syl-001",
        title="Algebra",
        order=1,
        activities=[
            Activity(
                unit_id="unit-001",
                title="Variables",
                activity_type=ActivityType.COURSE,
                content="...",
            )
        ],
    )
    assert len(u.activities) == 1
    assert u.activities[0].unit_id == "unit-001"


def test_syllabus_full_dump():
    s = Syllabus(
        title="Math 10",
        subject="Mathematics",
        audience=Audience(grade_level=GradeLevel.HIGH, language="en"),
    )
    dumped = s.model_dump()
    assert dumped["audience"]["grade_level"] == "high"


def test_activity_draft_golden_five():
    """ActivityDraft encodes the FINAL_MPFE 'golden five' contract."""
    d = ActivityDraft(
        topic="Fractions",
        syllabus_id="syl-001",
        unit_id="unit-001",
        grade_level=GradeLevel.MIDDLE,
        constraints=["no calculators"],
        num_activities=3,
        difficulty=2,
    )
    assert d.num_activities == 3
    assert d.activity_type == ActivityType.EXERCISE
    assert "no calculators" in d.constraints


def test_user_role_enum():
    assert UserRole.STUDENT.value == "student"
    assert UserRole.TEACHER.value == "teacher"
    assert UserRole.ADMIN.value == "admin"


def test_bloom_level_enum():
    assert BloomLevel.UNDERSTAND.value == "understand"
