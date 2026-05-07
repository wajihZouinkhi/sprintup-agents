"""LangChain tools that wrap the SprintUp curriculum MCP server.

For local development we call the underlying DB helpers directly
(in-process, same as the MCP server itself). For a multi-process or
remote setup, swap these implementations for real MCP client calls
(see ``src/mcp_servers/curriculum_server.py`` for the wire format and
the README for an example using ``mcp.client.stdio``).
"""

from __future__ import annotations

from langchain_core.tools import tool

from src.database.db import (
    create_activity_row,
    create_syllabus_row,
    create_unit_row,
    get_activity_dict,
    get_syllabus_dict,
    list_activities_dicts,
    list_syllabuses_dicts,
    list_units_dicts,
    search_activities_dicts,
    to_json,
)
from src.tools.vector_search import find_similar_activities, index_activity

# ---------- READ ----------


@tool
async def mcp_list_syllabuses() -> str:
    """[MCP curriculum] List all syllabuses (id, title, subject)."""
    return to_json(await list_syllabuses_dicts())


@tool
async def mcp_get_syllabus(syllabus_id: str) -> str:
    """[MCP curriculum] Read full syllabus with units and activities."""
    syl = await get_syllabus_dict(syllabus_id)
    return to_json(syl) if syl else "null"


@tool
async def mcp_list_units(syllabus_id: str) -> str:
    """[MCP curriculum] List units in a syllabus (lightweight metadata)."""
    return to_json(await list_units_dicts(syllabus_id))


@tool
async def mcp_list_activities(unit_id: str) -> str:
    """[MCP curriculum] List activities in a unit (id, title, type, difficulty, objectives).

    USE THIS BEFORE creating a new activity to enforce idempotency
    (list before create, skip if exists).
    """
    return to_json(await list_activities_dicts(unit_id))


@tool
async def mcp_get_activity(activity_id: str) -> str:
    """[MCP curriculum] Read the full body of one activity."""
    a = await get_activity_dict(activity_id)
    return to_json(a) if a else "null"


@tool
async def mcp_search_activities(query: str, limit: int = 10) -> str:
    """[MCP curriculum] Title-LIKE search. Use BEFORE creating to spot exact duplicates."""
    return to_json(await search_activities_dicts(query, limit))


@tool
async def mcp_find_similar_activities(query: str, k: int = 5) -> str:
    """[MCP curriculum] Semantic duplicate detection via embeddings.

    Returns activities whose meaning is close to the query. CRITICAL:
    the activity-mcp agent MUST call this before creating new content
    to avoid pedagogical duplication.
    """
    return to_json(find_similar_activities(query, k=k))


# ---------- WRITE ----------


@tool
async def mcp_create_syllabus(
    title: str,
    subject: str,
    description: str = "",
    duration_hours: int | None = None,
    target_outcome: str = "",
) -> str:
    """[MCP curriculum] Create a new syllabus.

    REQUIRED before-call: ``mcp_list_syllabuses`` to confirm no duplicate exists.
    """
    row = await create_syllabus_row(
        title=title,
        subject=subject,
        description=description,
        duration_hours=duration_hours,
        target_outcome=target_outcome or None,
    )
    return to_json(row)


@tool
async def mcp_create_unit(
    syllabus_id: str,
    title: str,
    description: str = "",
    order_index: int = 0,
    learning_objectives: list[str] | None = None,
) -> str:
    """[MCP curriculum] Create a unit in a syllabus.

    REQUIRED before-call: ``mcp_list_units(syllabus_id)`` to avoid duplicates.
    """
    row = await create_unit_row(
        syllabus_id=syllabus_id,
        title=title,
        description=description,
        order_index=order_index,
        learning_objectives=learning_objectives or [],
    )
    return to_json(row)


@tool
async def mcp_create_activity(
    unit_id: str,
    title: str,
    activity_type: str,
    content: str,
    description: str = "",
    difficulty: int = 3,
    duration_min: int | None = None,
    bloom_level: str = "",
    learning_objectives: list[str] | None = None,
    prerequisites: list[str] | None = None,
    key_terms: list[str] | None = None,
) -> str:
    """[MCP curriculum] Create an activity in a unit and index it for similarity search.

    REQUIRED before-call sequence:
    1. ``mcp_list_activities(unit_id)``        - check title/order duplicates
    2. ``mcp_find_similar_activities(query)``  - check semantic duplicates
    3. only then ``mcp_create_activity(...)``
    """
    row = await create_activity_row(
        unit_id=unit_id,
        title=title,
        activity_type=activity_type,
        content=content,
        description=description,
        difficulty=difficulty,
        duration_min=duration_min,
        bloom_level=bloom_level or None,
        learning_objectives=learning_objectives or [],
        prerequisites=prerequisites or [],
        key_terms=key_terms or [],
    )
    index_activity(
        activity_id=row["id"],
        title=row["title"],
        content=row["content"],
        metadata={
            "title": row["title"],
            "activity_type": row["activity_type"],
            "unit_id": row["unit_id"],
            "difficulty": row["difficulty"],
        },
    )
    return to_json(row)


# Read/write registries — agents pick subsets to enforce least privilege.

READ_TOOLS = [
    mcp_list_syllabuses,
    mcp_get_syllabus,
    mcp_list_units,
    mcp_list_activities,
    mcp_get_activity,
    mcp_search_activities,
    mcp_find_similar_activities,
]

WRITE_TOOLS = [
    mcp_create_syllabus,
    mcp_create_unit,
    mcp_create_activity,
]
