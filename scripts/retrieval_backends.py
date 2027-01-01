#!/usr/bin/env python3
"""Provider-neutral retrieval backend contracts for Costume Atlas.

No embedding model or vector database is bundled. Hosts may inject an adapter
implementing VectorSearchBackend; deterministic ontology retrieval remains the
baseline and offline fallback.
"""
from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

from semantic_registry import semantic_search


@runtime_checkable
class VectorSearchBackend(Protocol):
    """Minimal contract expected from an optional vector-search provider."""

    name: str

    def search(self, query: str, entries: list[dict[str, Any]], limit: int) -> list[dict[str, Any]]:
        """Return rows shaped as {"id": entry_id, "score": similarity_score}."""
        ...


def hybrid_search(
    query: str,
    payload: dict[str, Any],
    *,
    vector_backend: VectorSearchBackend | None = None,
    limit: int = 10,
    filters: dict[str, list[str]] | None = None,
    filter_mode: str = "AND",
    category: str | None = None,
    semantic_weight: float = 0.65,
    vector_weight: float = 0.35,
) -> dict[str, Any]:
    """Blend ontology/lexical scores with an optional injected vector backend.

    If no backend is supplied, returns deterministic results unchanged. Vector
    scores are min-max normalized before weighted fusion. A vector backend must
    return finite numeric scores and known entry IDs; invalid rows are ignored.
    """
    if semantic_weight < 0 or vector_weight < 0 or semantic_weight + vector_weight <= 0:
        raise ValueError("weights must be non-negative and their sum must be positive")

    total_weight = semantic_weight + vector_weight
    normalized_semantic_weight = semantic_weight / total_weight
    normalized_vector_weight = vector_weight / total_weight

    entries = payload.get("entries", [])
    deterministic = semantic_search(
        query,
        payload,
        limit=max(limit, len(entries)),
        filters=filters,
        filter_mode=filter_mode,
        category=category,
    )
    if vector_backend is None:
        return {
            "mode": "deterministic_fallback",
            "backend": None,
            "results": deterministic[:max(1, limit)],
            "note": "未注入向量后端，使用确定性别名与关系检索。",
        }

    try:
        vector_rows = vector_backend.search(query, entries, max(limit, len(entries)))
    except Exception as exc:  # provider outages must not disable the offline baseline
        return {
            "mode": "deterministic_fallback",
            "backend": getattr(vector_backend, "name", vector_backend.__class__.__name__),
            "fallback_reason": "vector_backend_error",
            "error_type": type(exc).__name__,
            "results": deterministic[:max(1, limit)],
            "note": "向量后端调用失败，已回退到确定性别名与关系检索。",
        }
    known_ids = {str(entry.get("id")) for entry in entries}
    raw_scores: dict[str, float] = {}
    for row in vector_rows or []:
        try:
            entry_id = str(row["id"])
            score = float(row["score"])
        except (KeyError, TypeError, ValueError):
            continue
        if entry_id not in known_ids or not (score == score and abs(score) != float("inf")):
            continue
        raw_scores[entry_id] = max(raw_scores.get(entry_id, float("-inf")), score)

    if raw_scores:
        low, high = min(raw_scores.values()), max(raw_scores.values())
        if high == low:
            normalized = {key: 1.0 for key in raw_scores}
        else:
            normalized = {key: (value - low) / (high - low) for key, value in raw_scores.items()}
    else:
        normalized = {}

    lexical_by_id = {row["id"]: row for row in deterministic}
    max_lexical = max((row.get("score", 0) for row in deterministic), default=0) or 1
    candidate_ids = set(lexical_by_id) | set(normalized)
    blended = []
    for entry_id in candidate_ids:
        lexical_row = lexical_by_id.get(entry_id)
        vector_score = normalized.get(entry_id, 0.0)
        lexical_score = (lexical_row.get("score", 0) / max_lexical) if lexical_row else 0.0
        combined = normalized_semantic_weight * lexical_score + normalized_vector_weight * vector_score
        base = dict(lexical_row or {"id": entry_id, "direct_matches": [], "related_matches": [], "expansion_evidence": []})
        base.update({
            "score": round(combined, 6),
            "score_components": {
                "deterministic": round(lexical_score, 6),
                "vector": round(vector_score, 6),
                "semantic_weight": normalized_semantic_weight,
                "vector_weight": normalized_vector_weight,
            },
        })
        blended.append(base)

    # Apply the same structured filters to vector-only results as deterministic hits.
    from semantic_registry import _matches_filters  # local import keeps the public surface small
    entry_by_id = {str(entry.get("id")): entry for entry in entries}
    enriched = []
    for row in blended:
        source_entry = entry_by_id[row["id"]]
        if not _matches_filters(source_entry, filters, filter_mode, category):
            continue
        row.setdefault("name_zh", source_entry.get("name_zh"))
        row.setdefault("name_en", source_entry.get("name_en"))
        row.setdefault("category", source_entry.get("category"))
        row.setdefault("source_file", source_entry.get("source_file"))
        enriched.append(row)
    blended = enriched
    blended.sort(key=lambda row: (-row["score"], row["id"]))
    return {
        "mode": "hybrid",
        "backend": getattr(vector_backend, "name", vector_backend.__class__.__name__),
        "results": blended[:max(1, limit)],
        "note": "确定性语义检索与外部向量后端加权融合；向量模型及存储由调用方提供。",
    }
