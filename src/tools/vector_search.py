"""ChromaDB-backed semantic duplicate detection.

Used by the context-aware activity-generation agent (#2) to enforce the
**no-duplication rule** from the SprintUp Development Guide.

The store is persisted on disk at ``CHROMA_PERSIST_DIR`` and reuses the
``OpenAIEmbeddings`` model. We **never** instantiate Chroma at import time —
some deployments run without an OpenAI key, so we lazy-init on first use
and gracefully no-op if embeddings cannot be created.
"""

from __future__ import annotations

import logging
from typing import Any

from src.config import SETTINGS

log = logging.getLogger(__name__)

_vectorstore: Any | None = None
_initialised: bool = False


def _make_store() -> Any | None:
    global _vectorstore, _initialised
    if _initialised:
        return _vectorstore
    _initialised = True

    if not SETTINGS.openai_api_key:
        log.warning("OPENAI_API_KEY not set — vector_search will return no results.")
        return None
    try:
        from langchain_chroma import Chroma  # type: ignore[import-not-found]
        from langchain_openai import OpenAIEmbeddings
    except ImportError:
        log.warning("langchain_chroma not available — vector_search disabled.")
        return None

    try:
        embeddings = OpenAIEmbeddings(
            api_key=SETTINGS.openai_api_key,
            base_url=SETTINGS.openai_base_url,
        )
        _vectorstore = Chroma(
            collection_name="sprintup-activities",
            embedding_function=embeddings,
            persist_directory=SETTINGS.chroma_persist_dir,
        )
    except Exception as exc:  # pragma: no cover - defensive
        log.warning("Failed to initialise Chroma vectorstore: %s", exc)
        _vectorstore = None
    return _vectorstore


def index_activity(activity_id: str, title: str, content: str, metadata: dict[str, Any] | None = None) -> bool:
    """Add an activity to the vector index. Returns True on success."""
    store = _make_store()
    if store is None:
        return False
    meta = {"activity_id": activity_id, **(metadata or {})}
    try:
        store.add_texts(
            texts=[f"{title}\n\n{content}"],
            metadatas=[meta],
            ids=[activity_id],
        )
        return True
    except Exception as exc:  # pragma: no cover - defensive
        log.warning("Failed to index activity %s: %s", activity_id, exc)
        return False


def find_similar_activities(query: str, k: int = 5, threshold: float = 0.20) -> list[dict[str, Any]]:
    """Return up to ``k`` activities whose embedding distance is below ``threshold``.

    Chroma returns L2 distances by default — *lower is more similar*.
    A threshold of 0.20 catches near-duplicates while still allowing
    legitimate variations on a topic.
    """
    store = _make_store()
    if store is None:
        return []
    try:
        results = store.similarity_search_with_score(query, k=k)
    except Exception as exc:  # pragma: no cover - defensive
        log.warning("similarity_search failed: %s", exc)
        return []

    out: list[dict[str, Any]] = []
    for doc, score in results:
        if score is not None and score > threshold:
            continue
        out.append(
            {
                "activity_id": doc.metadata.get("activity_id"),
                "title": doc.metadata.get("title"),
                "score": score,
                "snippet": doc.page_content[:200],
            }
        )
    return out


def reindex_from_db_dicts(activities: list[dict[str, Any]]) -> int:
    """Bulk-index activities pulled from the database."""
    indexed = 0
    for a in activities:
        ok = index_activity(
            activity_id=a["id"],
            title=a["title"],
            content=a.get("content", ""),
            metadata={
                "title": a["title"],
                "activity_type": a.get("activity_type"),
                "unit_id": a.get("unit_id"),
                "difficulty": a.get("difficulty"),
            },
        )
        if ok:
            indexed += 1
    return indexed
