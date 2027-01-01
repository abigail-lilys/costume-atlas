#!/usr/bin/env python3
"""Alias-aware, relation-aware semantic retrieval helpers for Costume Atlas.

This is deterministic lexical/ontology expansion, not an embedding model.
"""
from __future__ import annotations

import re
import unicodedata
from collections import defaultdict
from typing import Any


TAG_FIELDS = (
    "tags_cut", "tags_material", "tags_accessory", "tags_state",
    "tags_silhouette", "tags_opening", "tags_closure", "tags_connection",
)
FACET_FIELDS = ("garment_forms", "style_themes", "wearing_contexts")
ALL_NODE_FIELDS = (*TAG_FIELDS, *FACET_FIELDS)


def normalize_term(value: str) -> str:
    """NFKC/casefold text and normalize separators for reliable alias matching."""
    text = unicodedata.normalize("NFKC", str(value or "")).casefold()
    text = text.replace("_", " ").replace("-", " ")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def collect_nodes(tags_doc: dict, facets_doc: dict) -> dict[str, dict[str, Any]]:
    """Collect every canonical tag/facet ID and its human-readable metadata."""
    nodes: dict[str, dict[str, Any]] = {}

    def add_items(items, kind: str):
        for item in items or []:
            if not isinstance(item, dict) or not item.get("id"):
                continue
            node_id = str(item["id"])
            node = {
                "id": node_id,
                "kind": kind,
                "zh": str(item.get("zh", "")),
                "en": str(item.get("en", "")),
                "ja": str(item.get("ja", "")),
                "definition": str(item.get("definition", "")),
                "description": str(item.get("description", "")),
                "visual_cues": list(item.get("visual_cues", []) or []),
                "aliases": list(item.get("aliases", []) or []),
            }
            if node_id in nodes:
                raise ValueError(f"重复的语义节点 ID: {node_id}")
            nodes[node_id] = node

    for dimension, config in tags_doc.get("dimensions", {}).items():
        add_items(config.get("items", []), f"legacy_tag:{dimension}")
    for dimension, config in tags_doc.get("structure_dimensions", {}).items():
        add_items(config.get("items", []), f"structure_tag:{dimension}")
    for dimension, config in facets_doc.get("dimensions", {}).items():
        add_items(config.get("items", []), f"facet:{dimension}")
    return nodes


def build_semantic_registry(tags_doc: dict, facets_doc: dict, relations_doc: dict) -> dict:
    """Build a serializable semantic registry for Web and AI/RAG consumers."""
    nodes = collect_nodes(tags_doc, facets_doc)
    governance = tags_doc.get("governance", {}) or {}
    lifecycle = governance.get("lifecycle", {}) or {}
    default_status = lifecycle.get("default_status", "active")
    overrides = lifecycle.get("overrides", {}) or {}

    alias_targets: dict[str, set[str]] = defaultdict(set)
    node_terms: dict[str, set[str]] = defaultdict(set)
    for node_id, node in nodes.items():
        for key in ("zh", "en", "ja", "id"):
            term = node_id if key == "id" else node.get(key, "")
            normalized = normalize_term(term)
            if normalized:
                alias_targets[normalized].add(node_id)
                node_terms[node_id].add(term)
        for term in node.get("aliases", []):
            normalized = normalize_term(term)
            if normalized:
                alias_targets[normalized].add(node_id)
                node_terms[node_id].add(str(term))

    explicit_aliases = governance.get("aliases", []) or []
    for alias in explicit_aliases:
        term = str(alias.get("term", ""))
        target = str(alias.get("target", ""))
        normalized = normalize_term(term)
        if normalized and target:
            alias_targets[normalized].add(target)
            node_terms[target].add(term)

    for node_id, node in nodes.items():
        override = overrides.get(node_id, {}) or {}
        node["status"] = override.get("status", default_status)
        node["replacement"] = override.get("replacement")
        node["lifecycle_reason"] = override.get("reason", "")

    alias_index = {
        term: sorted(targets)
        for term, targets in sorted(alias_targets.items())
        if targets
    }
    relations = relations_doc.get("relations", []) or []
    return {
        "version": str(governance.get("version", "unknown")),
        "default_status": default_status,
        "lifecycle_overrides": overrides,
        "nodes": nodes,
        "node_terms": {key: sorted(values) for key, values in node_terms.items()},
        "alias_index": alias_index,
        "relation_version": str(relations_doc.get("version", "unknown")),
        "relation_types": relations_doc.get("relation_types", {}) or {},
        "relations": relations,
        "legacy_cut_migrations": tags_doc.get("legacy_cut_migrations", {}) or {},
    }


def entry_semantics(meta: dict, registry: dict) -> tuple[list[str], list[str], list[str]]:
    """Return node IDs, human-readable semantic terms, and descriptions for an entry."""
    node_ids: set[str] = set()
    for field in ALL_NODE_FIELDS:
        values = meta.get(field, [])
        if isinstance(values, list):
            node_ids.update(str(value) for value in values if value)
    terms: set[str] = set()
    descriptions: set[str] = set()
    nodes = registry.get("nodes", {})
    node_terms = registry.get("node_terms", {})
    for node_id in node_ids:
        terms.update(node_terms.get(node_id, []))
        node = nodes.get(node_id, {})
        if node.get("definition"):
            descriptions.add(node["definition"])
        if node.get("description"):
            descriptions.add(node["description"])
        descriptions.update(str(value) for value in node.get("visual_cues", []) if value)
    return sorted(node_ids), sorted(terms), sorted(descriptions)


def resolve_query_nodes(query: str, registry: dict) -> tuple[list[str], list[str], list[str]]:
    """Resolve direct alias hits and one-hop relations configured for query expansion."""
    normalized_query = normalize_term(query)
    alias_index = registry.get("alias_index", {})
    direct: set[str] = set()
    matched_terms: list[str] = []
    # Longest terms first; this keeps compound labels visible while still allowing
    # multiple distinct concepts in a single query, e.g. 奶牛纹 + 比基尼.
    for term in sorted(alias_index, key=lambda value: (-len(value), value)):
        if len(term) < 2:
            continue
        if term in normalized_query:
            ids = alias_index[term]
            direct.update(ids)
            matched_terms.append(term)

    expanded: set[str] = set()
    relation_types = registry.get("relation_types", {})
    # Legacy cut aliases transparently project to their canonical P2 structural ID.
    legacy_migrations = registry.get("legacy_cut_migrations", {})
    for legacy_id in list(direct):
        migration = legacy_migrations.get(legacy_id)
        if migration:
            expanded.add(str(migration.get("id", "")))

    for edge in registry.get("relations", []):
        source, target = edge.get("source"), edge.get("target")
        relation_type = relation_types.get(edge.get("type"), {})
        mode = relation_type.get("query_expansion", "none")
        if mode == "target" and source in direct:
            expanded.add(target)
        elif mode == "neighbor":
            if source in direct:
                expanded.add(target)
            if relation_type.get("symmetric") and target in direct:
                expanded.add(source)
    expanded.difference_update(direct)
    return sorted(direct), sorted(expanded), sorted(set(matched_terms))


def semantic_search(query: str, payload: dict, limit: int = 10, expand_relations: bool = True) -> list[dict]:
    """Rank entries with direct aliases first and explicit relation expansions second."""
    registry = payload.get("semantic_registry", {})
    direct, expanded, matched_terms = resolve_query_nodes(query, registry)
    if not expand_relations:
        expanded = []
    direct_set, expanded_set = set(direct), set(expanded)
    normalized_query = normalize_term(query)
    results = []

    for entry in payload.get("entries", []):
        entry_nodes = set(entry.get("semantic_node_ids", []))
        direct_hits = sorted(entry_nodes & direct_set)
        expanded_hits = sorted(entry_nodes & expanded_set)
        blob = normalize_term(entry.get("search_blob", ""))
        lexical_hit = bool(normalized_query and normalized_query in blob)
        score = 5 * len(direct_hits) + 2 * len(expanded_hits)
        if lexical_hit:
            score += 1
        if score:
            expansion_evidence = []
            for edge in registry.get("relations", []):
                source, target = edge.get("source"), edge.get("target")
                relation_type = registry.get("relation_types", {}).get(edge.get("type"), {})
                used = (source in direct_set and target in entry_nodes and target in expanded_set)
                if relation_type.get("symmetric"):
                    used = used or (
                        target in direct_set and source in entry_nodes and source in expanded_set
                    )
                if used:
                    expansion_evidence.append({
                        "type": edge.get("type"),
                        "source": source,
                        "target": target,
                        "rationale": edge.get("rationale", ""),
                    })
            for legacy_id, migration in registry.get("legacy_cut_migrations", {}).items():
                if (legacy_id in direct_set and migration.get("id") in expanded_set
                        and migration.get("id") in entry_nodes):
                    expansion_evidence.append({
                        "type": "legacy_migration",
                        "source": legacy_id,
                        "target": migration.get("id"),
                        "rationale": "旧版 tags_cut 兼容字段映射到 P2 规范结构标签。",
                    })
            results.append({
                "id": entry.get("id"),
                "name_zh": entry.get("name_zh"),
                "name_en": entry.get("name_en"),
                "category": entry.get("category"),
                "score": score,
                "direct_matches": direct_hits,
                "related_matches": expanded_hits,
                "matched_terms": matched_terms,
                "expansion_evidence": expansion_evidence,
                "source_file": entry.get("source_file"),
            })

    results.sort(key=lambda item: (-item["score"], item["id"] or ""))
    return results[:max(1, limit)]
