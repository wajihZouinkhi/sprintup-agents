"""Settings tier resolution tests."""

from __future__ import annotations

from src.config import LLMTier, load_settings


def test_settings_load_defaults(monkeypatch):
    for k in (
        "OPENAI_API_KEY",
        "OPENAI_BASE_URL",
        "LLM_MODEL_SUPERVISOR",
        "LLM_MODEL_WRITER",
        "LLM_MODEL_CRITIC",
        "LLM_MODEL_UTILITY",
    ):
        monkeypatch.delenv(k, raising=False)
    s = load_settings()
    assert s.supervisor_tier.model == "gpt-4o"
    assert s.writer_tier.model == "gpt-4o"
    assert s.critic_tier.model == "gpt-4o-mini"
    assert s.utility_tier.model == "gpt-4o-mini"


def test_settings_supervisor_hops_cap_default(monkeypatch):
    monkeypatch.delenv("SUPERVISOR_HOPS_MAX", raising=False)
    s = load_settings()
    assert s.supervisor_hops_max == 4


def test_settings_supervisor_hops_cap_override(monkeypatch):
    monkeypatch.setenv("SUPERVISOR_HOPS_MAX", "7")
    s = load_settings()
    assert s.supervisor_hops_max == 7


def test_llm_tier_dataclass_fields():
    t = LLMTier(name="x", model="gpt-4o", temperature=0.5)
    assert t.name == "x"
    assert t.temperature == 0.5
