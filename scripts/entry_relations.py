#!/usr/bin/env python3
"""Entry-to-entry design relations, kept separate from semantic concept edges."""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from typing import Any
from urllib.parse import urlparse

VALID_REVIEW_STATUSES = {"needs_review", "verified", "rejected"}
VALID_EVIDENCE_BASES = {
    "editorial_hypothesis", "curatorial_definition", "corpus_observation", "external_source"
}
VALID_EVIDENCE_KINDS = {
    "external_source", "internal_entry", "corpus_observation", "expert_review", "curatorial_definition"
}


def _iso_date(value: Any) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
        return True
    except ValueError:
        return False


def _validate_evidence(edge: dict, label: str, errors: list[str]) -> None:
    basis = edge.get("evidence_basis")
    status = edge.get("review_status")
    records = edge.get("evidence_records", [])
    if not isinstance(basis, str) or basis not in VALID_EVIDENCE_BASES:
        errors.append(f"{label}: evidence_basis 无效或缺失: {basis}")
    if not isinstance(status, str) or status not in VALID_REVIEW_STATUSES:
        errors.append(f"{label}: review_status 无效或缺失: {status}")
    if not isinstance(records, list):
        errors.append(f"{label}: evidence_records 必须是数组")
        records = []
    valid_records = []
    for index, record in enumerate(records):
        prefix = f"{label}: evidence_records[{index}]"
        if not isinstance(record, dict):
            errors.append(f"{prefix} 必须是对象")
            continue
        kind = record.get("kind")
        if not isinstance(kind, str) or kind not in VALID_EVIDENCE_KINDS:
            errors.append(f"{prefix} kind 无效: {kind}")
            continue
        if not str(record.get("title", "")).strip():
            errors.append(f"{prefix} 缺少 title")
        if kind == "external_source":
            parsed = urlparse(str(record.get("uri", "")))
            if parsed.scheme not in {"http", "https"} or not parsed.netloc:
                errors.append(f"{prefix} external_source 必须提供有效 http(s) uri")
        elif kind == "internal_entry":
            if not (record.get("entry_id") or record.get("path")):
                errors.append(f"{prefix} internal_entry 必须提供 entry_id 或 path")
        elif kind == "corpus_observation":
            try:
                sample_size = int(record.get("sample_size", 0))
            except (TypeError, ValueError):
                sample_size = 0
            if not str(record.get("dataset", "")).strip() or sample_size < 1:
                errors.append(f"{prefix} corpus_observation 必须提供 dataset 与正整数 sample_size")
        elif kind == "expert_review":
            if not str(record.get("reviewer", "")).strip() or not _iso_date(record.get("reviewed_at")):
                errors.append(f"{prefix} expert_review 必须提供 reviewer 与 ISO 日期 reviewed_at")
        elif kind == "curatorial_definition":
            if not str(record.get("curator", "")).strip() or not _iso_date(record.get("recorded_at")):
                errors.append(f"{prefix} curatorial_definition 必须提供 curator 与 ISO 日期 recorded_at")
        valid_records.append(record)

    expected_kind = {
        "external_source": "external_source",
        "corpus_observation": "corpus_observation",
        "curatorial_definition": "curatorial_definition",
    }.get(basis)
    if expected_kind and not any(record.get("kind") == expected_kind for record in valid_records):
        errors.append(f"{label}: evidence_basis={basis} 缺少匹配的 {expected_kind} 来源记录")

    if status == "needs_review" and not str(edge.get("evidence_gap", "")).strip():
        errors.append(f"{label}: needs_review 必须说明 evidence_gap")
    if status in {"verified", "rejected"}:
        if not str(edge.get("reviewed_by", "")).strip() or not _iso_date(edge.get("reviewed_at")):
            errors.append(f"{label}: 已审核/驳回时必须提供 reviewed_by 与 ISO 日期 reviewed_at")
        if not valid_records:
            errors.append(f"{label}: 已审核/驳回时必须提供 provenance evidence_records")
        if status == "verified" and basis == "editorial_hypothesis":
            errors.append(f"{label}: 编辑假设不得标记为 verified")


def validate_entry_relations(document: dict, known_entry_ids: set[str]) -> list[str]:
    """Return validation errors for entry relation registry; empty means valid."""
    errors: list[str] = []
    if not isinstance(document, dict):
        return ["entry_relations.yaml 顶层必须是对象"]
    relation_types = document.get("relation_types", {})
    relations = document.get("relations", [])
    if not isinstance(relation_types, dict) or not relation_types:
        errors.append("relation_types 必须是非空对象")
        relation_types = {}
    for type_id, config in relation_types.items():
        if not isinstance(type_id, str) or not isinstance(config, dict):
            errors.append(f"relation_types[{type_id!r}] 必须使用字符串 ID 和对象配置")
    if "variant_of" not in relation_types:
        errors.append("relation_types 缺少 variant_of")
    else:
        config = relation_types["variant_of"] or {}
        if not isinstance(config, dict):
            config = {}
        if config.get("direction") != "directed":
            errors.append("variant_of.direction 必须为 directed")
        if config.get("query_expansion") != "opt_in":
            errors.append("variant_of.query_expansion 必须为 opt_in")
    unexpected = set(relation_types) - {"variant_of"}
    if unexpected:
        errors.append(f"P8 v0.1 暂不支持其他词条关系类型: {sorted(unexpected)}")
    if not isinstance(relations, list):
        errors.append("relations 必须是数组")
        return errors

    seen: set[tuple[str, str, str]] = set()
    graph: dict[str, set[str]] = defaultdict(set)
    for index, edge in enumerate(relations):
        label = f"relations[{index}]"
        if not isinstance(edge, dict):
            errors.append(f"{label} 必须是对象")
            continue
        source = edge.get("source_entry")
        target = edge.get("target_entry")
        relation_type = edge.get("type")
        if not isinstance(relation_type, str) or relation_type not in relation_types:
            errors.append(f"{label}: 未注册词条关系类型: {relation_type}")
            continue
        if not isinstance(source, str) or source not in known_entry_ids:
            errors.append(f"{label}: source_entry 不存在: {source}")
        if not isinstance(target, str) or target not in known_entry_ids:
            errors.append(f"{label}: target_entry 不存在: {target}")
        if source == target and source is not None:
            errors.append(f"{label}: 不允许自环: {source}")
        if not str(edge.get("rationale", "")).strip():
            errors.append(f"{label}: 缺少 rationale")
        for field in ("retained_anchors", "transformations"):
            values = edge.get(field)
            if not isinstance(values, list) or not values or any(not str(v).strip() for v in values):
                errors.append(f"{label}: {field} 必须是非空字符串数组")
        _validate_evidence(edge, label, errors)

        if isinstance(source, str) and isinstance(target, str):
            signature = (str(relation_type), source, target)
            if signature in seen:
                errors.append(f"{label}: 重复关系边: {source} {relation_type} {target}")
            seen.add(signature)
            if source in known_entry_ids and target in known_entry_ids and source != target:
                graph[source].add(target)

    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(node: str) -> bool:
        if node in visiting:
            return True
        if node in visited:
            return False
        visiting.add(node)
        for neighbor in graph.get(node, set()):
            if visit(neighbor):
                return True
        visiting.remove(node)
        visited.add(node)
        return False

    if any(visit(node) for node in list(graph) if node not in visited):
        errors.append("variant_of 关系存在循环")
    return errors


def build_entry_relation_index(document: dict, entries: list[dict]) -> dict:
    """Build a separate entry graph and non-searching parent/child links per entry."""
    by_id = {str(entry.get("id")): entry for entry in entries if entry.get("id")}
    for entry in entries:
        entry["related_entries"] = []
        entry["variant_parent_ids"] = []
        entry["variant_child_ids"] = []

    indexed_relations = []
    for edge in document.get("relations", []) or []:
        item = dict(edge)
        source = str(edge.get("source_entry", ""))
        target = str(edge.get("target_entry", ""))
        item["source_name_zh"] = by_id.get(source, {}).get("name_zh", source)
        item["target_name_zh"] = by_id.get(target, {}).get("name_zh", target)
        indexed_relations.append(item)
        if edge.get("review_status") == "rejected":
            continue
        source_entry = by_id.get(source)
        target_entry = by_id.get(target)
        if source_entry is None or target_entry is None:
            continue
        relation_type = edge.get("type")
        source_entry["variant_parent_ids"].append(target)
        target_entry["variant_child_ids"].append(source)
        source_entry["related_entries"].append({
            "id": target,
            "name_zh": target_entry.get("name_zh", target),
            "name_en": target_entry.get("name_en", target),
            "type": relation_type,
            "role": "prototype",
            "rationale": edge.get("rationale", ""),
            "review_status": edge.get("review_status", "needs_review"),
        })
        target_entry["related_entries"].append({
            "id": source,
            "name_zh": source_entry.get("name_zh", source),
            "name_en": source_entry.get("name_en", source),
            "type": relation_type,
            "role": "variant",
            "rationale": edge.get("rationale", ""),
            "review_status": edge.get("review_status", "needs_review"),
        })

    for entry in entries:
        entry["variant_parent_ids"] = sorted(set(entry["variant_parent_ids"]))
        entry["variant_child_ids"] = sorted(set(entry["variant_child_ids"]))
        entry["related_entries"].sort(key=lambda item: (item["role"], item["id"]))

    return {
        "version": str(document.get("version", "unknown")),
        "relation_types": document.get("relation_types", {}) or {},
        "relations": indexed_relations,
        "summary": {
            "total": len(indexed_relations),
            "needs_review": sum(1 for edge in indexed_relations if edge.get("review_status") == "needs_review"),
            "verified": sum(1 for edge in indexed_relations if edge.get("review_status") == "verified"),
            "rejected": sum(1 for edge in indexed_relations if edge.get("review_status") == "rejected"),
        },
        "policy": "Entry-level design relations are separate from semantic concept relations; variant expansion is opt-in and does not alter default search ranking.",
    }
