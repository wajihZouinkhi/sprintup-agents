"""Shared agent infrastructure: tiered LLM factory + structured-prompt helpers.

Pattern adopted from FINAL_MPFE:
- **Tiered LLMs** so each agent uses the right model for its job
  (supervisor uses best reasoning, utility tier uses cheap/fast).
- **Structured prompts** with the rigid template:
    Identity / Tools / Workflow / Output Schema / Quality Bar / Rules
"""

from __future__ import annotations

from typing import Literal

from langchain_openai import ChatOpenAI

from src.config import SETTINGS, LLMTier

Tier = Literal["supervisor", "writer", "critic", "utility"]


def _resolve_tier(tier: Tier) -> LLMTier:
    return {
        "supervisor": SETTINGS.supervisor_tier,
        "writer": SETTINGS.writer_tier,
        "critic": SETTINGS.critic_tier,
        "utility": SETTINGS.utility_tier,
    }[tier]


def create_llm(tier: Tier = "writer", *, temperature: float | None = None) -> ChatOpenAI:
    """Return a ``ChatOpenAI`` configured for the given tier.

    Pass ``temperature`` to override the tier default.
    """
    cfg = _resolve_tier(tier)
    kwargs: dict = {
        "model": cfg.model,
        "temperature": cfg.temperature if temperature is None else temperature,
    }
    if SETTINGS.openai_api_key:
        kwargs["api_key"] = SETTINGS.openai_api_key
    if SETTINGS.openai_base_url:
        kwargs["base_url"] = SETTINGS.openai_base_url
    return ChatOpenAI(**kwargs)


def structured_prompt(
    *,
    identity: str,
    tools: str,
    workflow: str,
    output_schema: str,
    quality_bar: str,
    rules: str,
) -> str:
    """Build a system prompt using the FINAL_MPFE template.

    Section order matters — the LLM treats earlier sections as having
    higher priority. ``rules`` (hard constraints) goes LAST so it stays
    fresh in context.
    """
    return (
        f"# Identity\n{identity.strip()}\n\n"
        f"# Tools\n{tools.strip()}\n\n"
        f"# Workflow\n{workflow.strip()}\n\n"
        f"# Output schema\n{output_schema.strip()}\n\n"
        f"# Quality bar\n{quality_bar.strip()}\n\n"
        f"# Rules\n{rules.strip()}"
    )
