"""Idempotent seed for local development.

Run with::

    poetry run python -m src.database.seed
"""

from __future__ import annotations

import asyncio

from sqlalchemy import select

from src.database.db import (
    ActivityRow,
    StudentRow,
    SubmissionRow,
    SyllabusRow,
    UnitRow,
    _make_engine,
    init_db,
)


async def _seed() -> None:
    await init_db()
    _, factory = _make_engine()
    assert factory is not None

    async with factory() as s:
        existing = (
            (await s.execute(select(SyllabusRow).where(SyllabusRow.id == "syl-001")))
            .scalars()
            .first()
        )
        if existing is not None:
            print("Seed already present, skipping.")
            return

        syllabus = SyllabusRow(
            id="syl-001",
            title="Mathematics Grade 10",
            subject="Mathematics",
            description="A grade-10 mathematics syllabus covering algebra, geometry and statistics.",
            audience={"grade_level": "high", "language": "en"},
            duration_hours=40,
            target_outcome="Solve real-world problems using algebra and geometry.",
        )
        s.add(syllabus)

        unit_a = UnitRow(
            id="unit-001",
            syllabus_id="syl-001",
            title="Algebra Fundamentals",
            description="Variables, linear equations and inequalities.",
            order_index=1,
            learning_objectives=["Solve linear equations", "Understand variables"],
        )
        unit_b = UnitRow(
            id="unit-002",
            syllabus_id="syl-001",
            title="Geometry Basics",
            description="Angles, triangles and the Pythagorean theorem.",
            order_index=2,
            learning_objectives=[
                "Calculate angles in triangles",
                "Apply Pythagorean theorem",
            ],
        )
        unit_c = UnitRow(
            id="unit-003",
            syllabus_id="syl-001",
            title="Statistics Intro",
            description="Mean, median, mode and basic data interpretation.",
            order_index=3,
            learning_objectives=["Compute mean, median and mode"],
        )
        s.add_all([unit_a, unit_b, unit_c])

        s.add_all(
            [
                ActivityRow(
                    id="act-001",
                    unit_id="unit-001",
                    title="Introduction to Variables",
                    description="A short course introducing variables.",
                    activity_type="course",
                    content="A variable is a symbol that represents an unknown number...",
                    difficulty=2,
                    learning_objectives=["Understand variables"],
                ),
                ActivityRow(
                    id="act-002",
                    unit_id="unit-001",
                    title="Solving Linear Equations",
                    description="Practice exercises for solving ax + b = c.",
                    activity_type="exercise",
                    content="Solve: 2x + 3 = 11",
                    difficulty=3,
                    learning_objectives=["Solve linear equations"],
                ),
            ]
        )

        student = StudentRow(
            id="student-001",
            name="Alice Martin",
            email="alice@example.com",
            grade="10",
        )
        s.add(student)
        s.add(
            SubmissionRow(
                id="sub-001",
                student_id="student-001",
                activity_id="act-002",
                content="x = 5 because 2(5)+3 = 13. Wait, let me redo: 2x = 8, so x = 4.",
                score=85,
            )
        )

        await s.commit()
        print("Seeded syllabus syl-001 with 3 units, 2 activities, 1 student, 1 submission.")


def main() -> None:
    asyncio.run(_seed())


if __name__ == "__main__":
    main()
