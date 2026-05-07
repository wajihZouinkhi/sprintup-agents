"""SQLite persistence layer."""

from src.database.db import (
    create_activity_row,
    create_syllabus_row,
    create_unit_row,
    finish_agent_run,
    get_activity_dict,
    get_syllabus_dict,
    init_db,
    list_activities_dicts,
    list_syllabuses_dicts,
    list_units_dicts,
    log_event,
    search_activities_dicts,
    start_agent_run,
    to_json,
)

__all__ = [
    "create_activity_row",
    "create_syllabus_row",
    "create_unit_row",
    "finish_agent_run",
    "get_activity_dict",
    "get_syllabus_dict",
    "init_db",
    "list_activities_dicts",
    "list_syllabuses_dicts",
    "list_units_dicts",
    "log_event",
    "search_activities_dicts",
    "start_agent_run",
    "to_json",
]
