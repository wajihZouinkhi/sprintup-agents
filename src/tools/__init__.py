"""Tool registries — each agent picks the subset it needs."""

from src.tools.analytics_tools import (
    mcp_get_completion_report,
    mcp_get_content_report,
    mcp_get_enrollment_report,
    mcp_get_user_stats,
)
from src.tools.curriculum_tools import (
    READ_TOOLS as CURRICULUM_READ_TOOLS,
)
from src.tools.curriculum_tools import (
    WRITE_TOOLS as CURRICULUM_WRITE_TOOLS,
)
from src.tools.curriculum_tools import (
    mcp_create_activity,
    mcp_create_syllabus,
    mcp_create_unit,
    mcp_find_similar_activities,
    mcp_get_activity,
    mcp_get_syllabus,
    mcp_list_activities,
    mcp_list_syllabuses,
    mcp_list_units,
    mcp_search_activities,
)
from src.tools.search_tools import build_pedagogical_plan, search_educational_content
from src.tools.student_tools import (
    mcp_get_student_progress,
    mcp_get_submissions,
    mcp_list_students,
    mcp_save_feedback,
)

__all__ = [
    "CURRICULUM_READ_TOOLS",
    "CURRICULUM_WRITE_TOOLS",
    "build_pedagogical_plan",
    "mcp_create_activity",
    "mcp_create_syllabus",
    "mcp_create_unit",
    "mcp_find_similar_activities",
    "mcp_get_activity",
    "mcp_get_completion_report",
    "mcp_get_content_report",
    "mcp_get_enrollment_report",
    "mcp_get_student_progress",
    "mcp_get_submissions",
    "mcp_get_syllabus",
    "mcp_get_user_stats",
    "mcp_list_activities",
    "mcp_list_students",
    "mcp_list_syllabuses",
    "mcp_list_units",
    "mcp_save_feedback",
    "mcp_search_activities",
    "search_educational_content",
]
