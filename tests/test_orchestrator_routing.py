"""Pure-logic tests for the orchestrator router (no LLM calls)."""

from __future__ import annotations

import json

from src.agents.orchestrator import _normalise_action, _safe_parse_decision


def test_safe_parse_clean_json():
    raw = '{"action":"activity_agent","reason":"fresh content","user_message":"x"}'
    d = _safe_parse_decision(raw)
    assert d["action"] == "activity_agent"


def test_safe_parse_with_code_fence():
    raw = """```json
{"action":"teacher_agent","reason":"r","user_message":"m"}
```"""
    d = _safe_parse_decision(raw)
    assert d["action"] == "teacher_agent"


def test_safe_parse_malformed_falls_back_to_reply():
    d = _safe_parse_decision("nope, not json at all")
    assert d["action"] == "reply"
    assert "JSON" in d["reason"] or "json" in d["reason"]


def test_normalise_invalid_action_falls_back_to_reply():
    assert _normalise_action({"action": "lol_random_agent"}) == "reply"


def test_normalise_strips_quotes():
    assert _normalise_action({"action": '"student_agent"'}) == "student_agent"


def test_decision_json_round_trip_keeps_fields():
    d = _safe_parse_decision(
        json.dumps(
            {"action": "admin_agent", "reason": "metrics", "user_message": "show kpis"}
        )
    )
    assert d["reason"] == "metrics"
    assert d["user_message"] == "show kpis"
