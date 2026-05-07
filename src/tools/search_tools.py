"""Generic helper tools available to every agent."""

from __future__ import annotations

from langchain_core.tools import tool


@tool
async def search_educational_content(query: str) -> str:
    """Search for relevant educational information.

    This is a *placeholder* — wire it to a real search API (Serper,
    Tavily, you-name-it) or to your in-house knowledge base for
    production use.
    """
    return (
        f"[search_educational_content] No external search backend configured. "
        f"Query was: {query!r}. Replace this with a real search call."
    )


@tool
async def build_pedagogical_plan(
    topic: str, grade_level: str, num_activities: int, difficulty: int
) -> str:
    """Build a structured pedagogical plan before generating activities.

    The plan enforces a learning progression:
        1st activity   = introduction (lower difficulty)
        middle ones    = practice (target difficulty)
        last activity  = assessment (slightly higher difficulty)
    """
    if num_activities <= 0:
        return "{}"
    progression = []
    for i in range(num_activities):
        if i == 0:
            phase = "introduction"
            diff = max(1, difficulty - 1)
        elif i == num_activities - 1:
            phase = "assessment"
            diff = min(5, difficulty + 1)
        else:
            phase = "practice"
            diff = difficulty
        progression.append({"index": i + 1, "phase": phase, "target_difficulty": diff})
    return str(
        {
            "topic": topic,
            "grade_level": grade_level,
            "num_activities": num_activities,
            "difficulty_curve": [p["target_difficulty"] for p in progression],
            "progression": progression,
        }
    )
