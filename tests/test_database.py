"""Database integration test — uses an isolated in-memory SQLite."""

from __future__ import annotations

import os

# Force in-memory DB BEFORE importing the db module.
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"

import pytest

from src.database.db import (
    create_activity_row,
    create_syllabus_row,
    create_unit_row,
    get_activity_dict,
    get_syllabus_dict,
    init_db,
    list_activities_dicts,
    list_syllabuses_dicts,
    list_units_dicts,
    search_activities_dicts,
)


@pytest.fixture(autouse=True)
async def _setup_db():
    await init_db()
    yield


async def test_create_and_list_syllabus():
    s = await create_syllabus_row(title="Test Syllabus", subject="Math")
    assert s["id"].startswith("syl-")
    rows = await list_syllabuses_dicts()
    assert any(r["id"] == s["id"] for r in rows)


async def test_create_unit_and_activity_round_trip():
    s = await create_syllabus_row(title="Round Trip", subject="Science")
    u = await create_unit_row(syllabus_id=s["id"], title="Unit 1", order_index=1)
    a = await create_activity_row(
        unit_id=u["id"],
        title="Atoms 101",
        activity_type="course",
        content="Atoms are tiny.",
        difficulty=2,
        learning_objectives=["Define atom"],
    )

    activities = await list_activities_dicts(u["id"])
    assert len(activities) == 1
    assert activities[0]["id"] == a["id"]
    assert activities[0]["title"] == "Atoms 101"
    # list view returns lightweight metadata only — no content body
    assert "content" not in activities[0]

    full = await get_activity_dict(a["id"])
    assert full is not None
    assert full["content"] == "Atoms are tiny."


async def test_get_syllabus_returns_full_hierarchy():
    s = await create_syllabus_row(title="Full Hierarchy", subject="Math")
    u = await create_unit_row(syllabus_id=s["id"], title="U", order_index=1)
    await create_activity_row(
        unit_id=u["id"],
        title="A",
        activity_type="exercise",
        content="...",
    )
    full = await get_syllabus_dict(s["id"])
    assert full is not None
    assert len(full["units"]) == 1
    assert len(full["units"][0]["activities"]) == 1


async def test_search_activities_by_title():
    s = await create_syllabus_row(title="Search", subject="Lang")
    u = await create_unit_row(syllabus_id=s["id"], title="U")
    await create_activity_row(
        unit_id=u["id"],
        title="Verbs and Tenses",
        activity_type="course",
        content="...",
    )
    results = await search_activities_dicts("verbs")
    assert any(r["title"] == "Verbs and Tenses" for r in results)


async def test_list_units_isolated_per_syllabus():
    a = await create_syllabus_row(title="A", subject="x")
    b = await create_syllabus_row(title="B", subject="y")
    await create_unit_row(syllabus_id=a["id"], title="A1")
    await create_unit_row(syllabus_id=b["id"], title="B1")
    a_units = await list_units_dicts(a["id"])
    b_units = await list_units_dicts(b["id"])
    assert {u["title"] for u in a_units} == {"A1"}
    assert {u["title"] for u in b_units} == {"B1"}
