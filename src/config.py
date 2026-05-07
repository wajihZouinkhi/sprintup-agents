"""Centralized configuration for SprintUp.

Adopts the FINAL_MPFE tiered-LLM pattern:
- supervisor tier — best reasoning, drives routing
- writer tier — good writing for activity / lesson generation
- critic tier — quality review, can be cheaper
- utility tier — fast/cheap classification, language detection
"""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


def _get(key: str, default: str | None = None) -> str | None:
    val = os.getenv(key)
    if val is None or val == "":
        return default
    return val


def _get_int(key: str, default: int) -> int:
    raw = _get(key)
    if raw is None:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


@dataclass(frozen=True)
class LLMTier:
    name: str
    model: str
    temperature: float


@dataclass(frozen=True)
class Settings:
    # LLM
    openai_api_key: str | None
    openai_base_url: str | None
    supervisor_tier: LLMTier
    writer_tier: LLMTier
    critic_tier: LLMTier
    utility_tier: LLMTier

    # Storage
    database_url: str
    redis_url: str
    chroma_persist_dir: str

    # Orchestrator
    supervisor_hops_max: int

    # MCP
    mcp_transport: str
    mcp_http_port: int

    # API
    api_host: str
    api_port: int
    log_level: str


def load_settings() -> Settings:
    return Settings(
        openai_api_key=_get("OPENAI_API_KEY"),
        openai_base_url=_get("OPENAI_BASE_URL"),
        supervisor_tier=LLMTier(
            name="supervisor",
            model=_get("LLM_MODEL_SUPERVISOR", "gpt-4o") or "gpt-4o",
            temperature=0.0,
        ),
        writer_tier=LLMTier(
            name="writer",
            model=_get("LLM_MODEL_WRITER", "gpt-4o") or "gpt-4o",
            temperature=0.7,
        ),
        critic_tier=LLMTier(
            name="critic",
            model=_get("LLM_MODEL_CRITIC", "gpt-4o-mini") or "gpt-4o-mini",
            temperature=0.2,
        ),
        utility_tier=LLMTier(
            name="utility",
            model=_get("LLM_MODEL_UTILITY", "gpt-4o-mini") or "gpt-4o-mini",
            temperature=0.0,
        ),
        database_url=_get("DATABASE_URL", "sqlite+aiosqlite:///./sprintup.db") or "sqlite+aiosqlite:///./sprintup.db",
        redis_url=_get("REDIS_URL", "redis://localhost:6379") or "redis://localhost:6379",
        chroma_persist_dir=_get("CHROMA_PERSIST_DIR", "./chroma_db") or "./chroma_db",
        supervisor_hops_max=_get_int("SUPERVISOR_HOPS_MAX", 4),
        mcp_transport=_get("MCP_TRANSPORT", "stdio") or "stdio",
        mcp_http_port=_get_int("MCP_HTTP_PORT", 8001),
        api_host=_get("API_HOST", "0.0.0.0") or "0.0.0.0",
        api_port=_get_int("API_PORT", 8000),
        log_level=_get("LOG_LEVEL", "INFO") or "INFO",
    )


SETTINGS = load_settings()
