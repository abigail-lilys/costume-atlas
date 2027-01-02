#!/usr/bin/env python3
"""Validate entry frontmatter with JSON Schema Draft 2020-12 plus registry rules."""
import json
import re
import sys
from datetime import datetime
from urllib.parse import urlparse
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
SCHEMA_PATH = ROOT / "schemas" / "entry.schema.json"
TAGS_PATH = ROOT / "schemas" / "tags.yaml"
FACETS_PATH = ROOT / "schemas" / "facets.yaml"
RELATIONS_PATH = ROOT / "schemas" / "relations.yaml"
ENTRY_RELATIONS_PATH = ROOT / "schemas" / "entry_relations.yaml"

# The frontmatter parser is shared with the index builder to avoid parser drift.
sys.path.insert(0, str(ROOT / "scripts"))
from build_index import parse_frontmatter  # noqa: E402
from semantic_registry import collect_nodes, normalize_term  # noqa: E402
from entry_relations import validate_entry_relations  # noqa: E402

TAG_FIELD_PREFIX = {
    "tags_cut": "cut.",
    "tags_material": "mat.",
    "tags_accessory": "acc.",
    "tags_state": "st.",
}
FACET_FIELD_PREFIX = {
    "garment_forms": "form.",
    "style_themes": "theme.",
    "wearing_contexts": "context.",
}
STRUCTURE_TAG_FIELD_PREFIX = {
    "tags_silhouette": "sil.",
    "tags_opening": "opening.",
    "tags_closure": "closure.",
    "tags_connection": "connection.",
}
FORBIDDEN_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"}


def load_yaml(path: Path):
    if not path.exists():
        raise FileNotFoundError(f"找不到 YAML 注册文件: {path.relative_to(ROOT)}")
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise ValueError(f"YAML 文件解析失败 {path.relative_to(ROOT)}: {exc}") from exc


def load_registries():
    tags_doc = load_yaml(TAGS_PATH)
    facets_doc = load_yaml(FACETS_PATH)
    relations_doc = load_yaml(RELATIONS_PATH)

    categories = {
        str(item.get("id"))
        for item in tags_doc.get("categories", [])
        if isinstance(item, dict) and item.get("id")
    }
    registered_tags = set()
    for dimension in tags_doc.get("dimensions", {}).values():
        for item in dimension.get("items", []):
            if isinstance(item, dict) and item.get("id"):
                registered_tags.add(str(item["id"]))

    registered_facets = {}
    for field, config in facets_doc.get("dimensions", {}).items():
        registered_facets[field] = {
            str(item.get("id"))
            for item in config.get("items", [])
            if isinstance(item, dict) and item.get("id")
        }

    registered_structure_tags = {}
    for dimension in tags_doc.get("structure_dimensions", {}).values():
        field = dimension.get("field")
        if field:
            registered_structure_tags[field] = {
                str(item.get("id"))
                for item in dimension.get("items", [])
                if isinstance(item, dict) and item.get("id")
            }
    legacy_cut_migrations = tags_doc.get("legacy_cut_migrations", {})
    legacy_cut_tags = {
        str(item.get("id"))
        for item in tags_doc.get("dimensions", {}).get("cut", {}).get("items", [])
        if isinstance(item, dict) and item.get("id")
    }
    return (categories, registered_tags, registered_facets, registered_structure_tags,
            legacy_cut_migrations, legacy_cut_tags, tags_doc, facets_doc, relations_doc)


def format_path(parts):
    return ".".join(str(part) for part in parts) if parts else "(root)"


def validate_evidence_records(records, label, errors):
    """Validate provenance records without pretending editorial notes are sources."""
    if not isinstance(records, list):
        errors.append(f"[CONFIG] {label} evidence_records 必须是数组")
        return False
    valid_kinds = {"external_source", "internal_entry", "corpus_observation", "expert_review", "curatorial_definition"}
    valid = True
    for index, record in enumerate(records):
        prefix = f"[CONFIG] {label} evidence_records[{index}]"
        if not isinstance(record, dict):
            errors.append(f"{prefix} 必须是对象")
            valid = False
            continue
        kind = record.get("kind")
        if kind not in valid_kinds:
            errors.append(f"{prefix} kind 无效: {kind}")
            valid = False
            continue
        if not str(record.get("title", "")).strip():
            errors.append(f"{prefix} 缺少 title")
            valid = False
        if kind == "external_source":
            uri = str(record.get("uri", "")).strip()
            parsed = urlparse(uri)
            if parsed.scheme not in {"http", "https"} or not parsed.netloc:
                errors.append(f"{prefix} external_source 必须提供有效 http(s) uri")
                valid = False
        elif kind == "internal_entry":
            if not (record.get("entry_id") or record.get("path")):
                errors.append(f"{prefix} internal_entry 必须提供 entry_id 或 path")
                valid = False
        elif kind == "corpus_observation":
            if not str(record.get("dataset", "")).strip():
                errors.append(f"{prefix} corpus_observation 必须提供 dataset")
                valid = False
            try:
                if int(record.get("sample_size", 0)) < 1:
                    raise ValueError
            except (TypeError, ValueError):
                errors.append(f"{prefix} corpus_observation sample_size 必须为正整数")
                valid = False
        elif kind == "expert_review":
            if not str(record.get("reviewer", "")).strip():
                errors.append(f"{prefix} expert_review 必须提供 reviewer")
                valid = False
            if not parse_iso_date(record.get("reviewed_at")):
                errors.append(f"{prefix} expert_review 必须提供 ISO 日期 reviewed_at")
                valid = False
        elif kind == "curatorial_definition":
            if not str(record.get("curator", "")).strip() or not parse_iso_date(record.get("recorded_at")):
                errors.append(f"{prefix} curatorial_definition 必须提供 curator 与 ISO 日期 recorded_at")
                valid = False
    return valid


def parse_iso_date(value):
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
        return True
    except ValueError:
        return False


def validate_evidence_basis_match(evidence_basis, evidence_records, label, errors):
    """Ensure the declared evidence basis is represented by an appropriate record."""
    expected_kind = {
        "external_source": "external_source",
        "corpus_observation": "corpus_observation",
        "curatorial_definition": "curatorial_definition",
    }.get(evidence_basis)
    if expected_kind and not any(
        isinstance(record, dict) and record.get("kind") == expected_kind
        for record in (evidence_records or [])
    ):
        errors.append(f"[CONFIG] {label} evidence_basis={evidence_basis} 缺少匹配的 {expected_kind} 来源记录")


def validate_review_gate(review_status, evidence_basis, evidence_records, reviewed_by, reviewed_at, label, errors):
    """A reviewed/verified decision must be attributable and backed by records."""
    if review_status not in {"verified", "rejected"}:
        return
    if not str(reviewed_by or "").strip() or not parse_iso_date(reviewed_at):
        errors.append(f"[CONFIG] {label} 已审核/驳回时必须提供 reviewer 与 ISO 日期")
    if not evidence_records:
        errors.append(f"[CONFIG] {label} 不得在没有 provenance evidence_records 时完成审核")
    if review_status == "verified" and evidence_basis == "editorial_hypothesis":
        errors.append(f"[CONFIG] {label} 的编辑假设不得标记为 verified")


def main():
    errors = []
    warnings = []
    seen_ids = {}
    entry_semantic_nodes = []

    try:
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        (categories, registered_tags, registered_facets, registered_structure_tags,
         legacy_cut_migrations, legacy_cut_tags, tags_doc, facets_doc, relations_doc) = load_registries()
        entry_relations_doc = load_yaml(ENTRY_RELATIONS_PATH)
    except (OSError, json.JSONDecodeError, ValueError, FileNotFoundError) as exc:
        print(f"CONFIG ERROR: {exc}")
        sys.exit(2)

    schema_categories = set(schema.get("properties", {}).get("category", {}).get("enum", []))
    if schema_categories != categories:
        errors.append(
            "[CONFIG] entry.schema.json 的 category enum 与 tags.yaml 不一致: "
            f"schema={sorted(schema_categories)}, registry={sorted(categories)}"
        )

    for field, prefix in FACET_FIELD_PREFIX.items():
        if field not in registered_facets:
            errors.append(f"[CONFIG] facets.yaml 缺少维度: {field}")
            continue
        if any(not value.startswith(prefix) for value in registered_facets[field]):
            errors.append(f"[CONFIG] facets.yaml 中 {field} 存在错误前缀，应为 {prefix}")

    for field, prefix in STRUCTURE_TAG_FIELD_PREFIX.items():
        if field not in registered_structure_tags:
            errors.append(f"[CONFIG] tags.yaml 缺少结构维度: {field}")
            continue
        if any(not value.startswith(prefix) for value in registered_structure_tags[field]):
            errors.append(f"[CONFIG] tags.yaml 中 {field} 存在错误前缀，应为 {prefix}")

    if set(legacy_cut_migrations) != legacy_cut_tags:
        errors.append(
            "[CONFIG] legacy_cut_migrations 必须覆盖全部旧 cut 标签: "
            f"missing={sorted(legacy_cut_tags - set(legacy_cut_migrations))}, "
            f"extra={sorted(set(legacy_cut_migrations) - legacy_cut_tags)}"
        )
    for legacy_id, target in legacy_cut_migrations.items():
        field = target.get("field") if isinstance(target, dict) else None
        target_id = target.get("id") if isinstance(target, dict) else None
        if field not in STRUCTURE_TAG_FIELD_PREFIX:
            errors.append(f"[CONFIG] {legacy_id} 的迁移目标字段无效: {field}")
        elif target_id not in registered_structure_tags.get(field, set()):
            errors.append(f"[CONFIG] {legacy_id} 的迁移目标未注册: {field}={target_id}")

    # P3: validate controlled vocabulary aliases, lifecycle metadata and relation graph.
    try:
        nodes = collect_nodes(tags_doc, facets_doc)
    except ValueError as exc:
        nodes = {}
        errors.append(f"[CONFIG] 语义节点注册错误: {exc}")

    governance = tags_doc.get("governance", {}) or {}
    lifecycle = governance.get("lifecycle", {}) or {}
    default_status = lifecycle.get("default_status", "active")
    overrides = lifecycle.get("overrides", {}) or {}
    valid_statuses = {"active", "deprecated", "retired"}
    if default_status not in valid_statuses:
        errors.append(f"[CONFIG] 无效的标签默认生命周期状态: {default_status}")
    for node_id, config in overrides.items():
        if node_id not in nodes:
            errors.append(f"[CONFIG] 生命周期状态引用未注册节点: {node_id}")
            continue
        config = config or {}
        status = config.get("status", "")
        if status not in valid_statuses:
            errors.append(f"[CONFIG] {node_id} 的生命周期状态无效: {status}")
        if status in {"deprecated", "retired"} and not str(config.get("reason", "")).strip():
            errors.append(f"[CONFIG] {node_id} 进入 {status} 状态时必须填写 reason")
        replacement = config.get("replacement")
        if replacement and replacement not in nodes:
            errors.append(f"[CONFIG] {node_id} 的 replacement 未注册: {replacement}")
        elif replacement:
            replacement_status = (overrides.get(replacement, {}) or {}).get("status", default_status)
            if replacement_status != "active":
                errors.append(f"[CONFIG] {node_id} 的 replacement 必须为 active: {replacement} ({replacement_status})")
        if replacement == node_id:
            errors.append(f"[CONFIG] {node_id} 不能替换为自身")

    explicit_aliases = governance.get("aliases", []) or []
    explicit_alias_terms = {}
    valid_review_statuses = {"needs_review", "verified", "rejected"}
    valid_alias_statuses = {"active", "deprecated", "retired"}
    valid_evidence_bases = {"editorial_hypothesis", "curatorial_definition", "corpus_observation", "external_source"}
    for alias in explicit_aliases:
        term = str(alias.get("term", "")).strip()
        target = str(alias.get("target", ""))
        locale = alias.get("locale")
        normalized = normalize_term(term)
        if not normalized:
            errors.append("[CONFIG] 标签别名不能为空")
            continue
        if target not in nodes:
            errors.append(f"[CONFIG] 别名 {term!r} 指向未注册节点: {target}")
        if locale not in {"zh-Hans", "zh-Hant", "ja", "en", "und"}:
            errors.append(f"[CONFIG] 别名 {term!r} 的 locale 无效: {locale}")
        alias_key = (normalized, locale)
        if alias_key in explicit_alias_terms:
            errors.append(
                f"[CONFIG] 显式别名在同一 locale 下重复或冲突: {term!r} ({locale}) -> "
                f"{explicit_alias_terms[alias_key]} / {target}"
            )
        explicit_alias_terms[alias_key] = target
        alias_status = alias.get("status")
        review_status = alias.get("review_status")
        evidence_basis = alias.get("evidence_basis")
        if alias_status not in valid_alias_statuses:
            errors.append(f"[CONFIG] 别名 {term!r} status 无效或缺失: {alias_status}")
        if review_status not in valid_review_statuses:
            errors.append(f"[CONFIG] 别名 {term!r} review_status 无效或缺失: {review_status}")
        if evidence_basis not in valid_evidence_bases:
            errors.append(f"[CONFIG] 别名 {term!r} evidence_basis 无效或缺失: {evidence_basis}")
        if review_status == "needs_review" and not str(alias.get("evidence_gap", "")).strip():
            errors.append(f"[CONFIG] 待审核别名 {term!r} 必须说明 evidence_gap")
        validate_evidence_records(alias.get("evidence_records", []), f"别名 {term!r}", errors)
        validate_evidence_basis_match(evidence_basis, alias.get("evidence_records") or [], f"别名 {term!r}", errors)
        if alias_status in {"deprecated", "retired"} and not str(alias.get("reason", "")).strip():
            errors.append(f"[CONFIG] 别名 {term!r} 进入 {alias_status} 状态时必须填写 reason")
        validate_review_gate(
            review_status, evidence_basis, alias.get("evidence_records") or [],
            alias.get("reviewed_by"), alias.get("reviewed_at"), f"别名 {term!r}", errors,
        )
        if target in overrides and (overrides[target] or {}).get("status") == "retired":
            errors.append(f"[CONFIG] 别名 {term!r} 不得指向 retired 节点: {target}")

    relation_types = relations_doc.get("relation_types", {}) or {}
    allowed_expansion_modes = {"none", "target", "neighbor"}
    for relation_id, config in relation_types.items():
        if config.get("query_expansion", "none") not in allowed_expansion_modes:
            errors.append(f"[CONFIG] 关系类型 {relation_id} 的 query_expansion 无效")
        inverse = config.get("inverse")
        if inverse and inverse not in relation_types:
            errors.append(f"[CONFIG] 关系类型 {relation_id} 的 inverse 未定义: {inverse}")
        elif inverse and relation_types.get(inverse, {}).get("inverse") != relation_id:
            errors.append(f"[CONFIG] 关系类型 {relation_id} 与 inverse={inverse} 未互相声明")
        if config.get("symmetric") and inverse != relation_id:
            errors.append(f"[CONFIG] 对称关系 {relation_id} 的 inverse 必须指向自身")

    seen_relations = set()
    narrower_graph = {}
    for edge in relations_doc.get("relations", []) or []:
        source, relation_id, target = edge.get("source"), edge.get("type"), edge.get("target")
        if relation_id not in relation_types:
            errors.append(f"[CONFIG] 未注册关系类型: {relation_id}")
            continue
        if source not in nodes:
            errors.append(f"[CONFIG] 关系 source 未注册: {source}")
        if target not in nodes:
            errors.append(f"[CONFIG] 关系 target 未注册: {target}")
        if source == target:
            errors.append(f"[CONFIG] 关系不能指向自身: {source}")
        if not str(edge.get("rationale", "")).strip():
            errors.append(f"[CONFIG] 关系缺少 rationale: {source} {relation_id} {target}")
        if edge.get("evidence_basis") not in {"editorial_hypothesis", "curatorial_definition", "corpus_observation", "external_source"}:
            errors.append(f"[CONFIG] 关系 evidence_basis 无效或缺失: {source} {relation_id} {target}")
        if edge.get("review_status") not in {"needs_review", "verified", "rejected"}:
            errors.append(f"[CONFIG] 关系 review_status 无效或缺失: {source} {relation_id} {target}")
        if edge.get("review_status") == "verified" and edge.get("evidence_basis") == "editorial_hypothesis":
            errors.append(f"[CONFIG] 编辑假设不得标记为 verified: {source} {relation_id} {target}")
        if edge.get("review_status") == "needs_review" and not str(edge.get("evidence_gap", "")).strip():
            errors.append(f"[CONFIG] 待审核关系必须说明 evidence_gap: {source} {relation_id} {target}")
        validate_evidence_records(
            edge.get("evidence_records", []), f"关系 {source} {relation_id} {target}", errors
        )
        validate_evidence_basis_match(
            edge.get("evidence_basis"), edge.get("evidence_records") or [],
            f"关系 {source} {relation_id} {target}", errors,
        )
        validate_review_gate(
            edge.get("review_status"), edge.get("evidence_basis"), edge.get("evidence_records") or [],
            edge.get("reviewed_by"), edge.get("reviewed_at"),
            f"关系 {source} {relation_id} {target}", errors,
        )
        config = relation_types[relation_id]
        pair = tuple(sorted((str(source), str(target)))) if config.get("symmetric") else (source, target)
        signature = (relation_id, pair)
        if signature in seen_relations:
            errors.append(f"[CONFIG] 重复关系边: {source} {relation_id} {target}")
        seen_relations.add(signature)
        if relation_id == "narrower_than":
            narrower_graph.setdefault(source, set()).add(target)

    # A taxonomy hierarchy must be acyclic.
    visiting, visited = set(), set()
    def visit_node(node_id):
        if node_id in visiting:
            return True
        if node_id in visited:
            return False
        visiting.add(node_id)
        for neighbor in narrower_graph.get(node_id, set()):
            if visit_node(neighbor):
                return True
        visiting.remove(node_id)
        visited.add(node_id)
        return False
    for node_id in list(narrower_graph):
        if visit_node(node_id):
            errors.append("[CONFIG] narrower_than 关系存在循环")
            break

    validator = Draft202012Validator(schema)
    md_files = sorted(DATA_DIR.rglob("*.md")) if DATA_DIR.exists() else []

    # 1. Keep binary artwork out of the metadata directory.
    if DATA_DIR.exists():
        for file_path in DATA_DIR.rglob("*"):
            if file_path.is_file() and file_path.suffix.lower() in FORBIDDEN_EXTS:
                errors.append(
                    f"[PRIVACY] 禁止在 data/ 中存放图片文件: {file_path.relative_to(ROOT)}"
                )

    # 2. Validate every entry against the actual Draft 2020-12 schema.
    for md_file in md_files:
        rel = md_file.relative_to(ROOT)
        try:
            meta, _ = parse_frontmatter(md_file.read_text(encoding="utf-8"))
        except yaml.YAMLError as exc:
            errors.append(f"[{rel}] YAML Frontmatter 解析失败: {exc}")
            continue

        if not meta:
            errors.append(f"[{rel}] 缺少有效的 YAML Frontmatter")
            continue

        for error in sorted(validator.iter_errors(meta), key=lambda item: list(item.absolute_path)):
            errors.append(
                f"[{rel}] Schema 错误 {format_path(error.absolute_path)}: {error.message}"
            )

        entry_id = str(meta.get("id", ""))
        category = str(meta.get("category", ""))
        if entry_id:
            if entry_id in seen_ids:
                errors.append(
                    f"[{rel}] ID 重复: {entry_id} (已存在于 {seen_ids[entry_id]})"
                )
            else:
                seen_ids[entry_id] = rel
            if category and not entry_id.startswith(category + "-"):
                errors.append(
                    f"[{rel}] 旧版目录分类与 ID 前缀不一致: id={entry_id}, category={category}"
                )
            if not md_file.stem.startswith(entry_id + "-"):
                errors.append(
                    f"[{rel}] 文件名应以稳定 ID 开头: {md_file.name}"
                )

        # Schema validates each namespace's shape; registries validate membership.
        for field, prefix in TAG_FIELD_PREFIX.items():
            values = meta.get(field, [])
            if not isinstance(values, list):
                continue  # A type error has already been reported by JSON Schema.
            for tag in values:
                tag = str(tag)
                if not tag.startswith(prefix):
                    continue  # A namespace error has already been reported by JSON Schema.
                if tag not in registered_tags:
                    errors.append(f"[{rel}] {field} 使用了未注册标签: {tag}")

        for field, prefix in FACET_FIELD_PREFIX.items():
            values = meta.get(field, [])
            if not isinstance(values, list):
                continue  # A type error has already been reported by JSON Schema.
            allowed = registered_facets.get(field, set())
            for facet in values:
                facet = str(facet)
                if facet.startswith(prefix) and facet not in allowed:
                    errors.append(f"[{rel}] {field} 使用了未注册分类维度值: {facet}")

        # Canonical structural dimensions are validated independently; the legacy cut field remains intact.
        for field, prefix in STRUCTURE_TAG_FIELD_PREFIX.items():
            values = meta.get(field, [])
            if not isinstance(values, list):
                continue  # A type error has already been reported by JSON Schema.
            allowed = registered_structure_tags.get(field, set())
            for tag in values:
                tag = str(tag)
                if tag.startswith(prefix) and tag not in allowed:
                    errors.append(f"[{rel}] {field} 使用了未注册结构标签: {tag}")

        # Every legacy cut tag must be represented by its registered canonical replacement.
        legacy_values = meta.get("tags_cut", [])
        if isinstance(legacy_values, list):
            for legacy_id in legacy_values:
                target = legacy_cut_migrations.get(str(legacy_id))
                if not target:
                    errors.append(f"[{rel}] tags_cut 缺少迁移映射: {legacy_id}")
                    continue
                target_field, target_id = target.get("field"), target.get("id")
                if target_id not in meta.get(target_field, []):
                    errors.append(
                        f"[{rel}] 旧标签尚未迁移: {legacy_id} -> {target_field}:{target_id}"
                    )

        # P3 lifecycle: retired terms are forbidden for current entries; deprecated terms warn.
        current_nodes = set()
        for field in (*TAG_FIELD_PREFIX, *FACET_FIELD_PREFIX, *STRUCTURE_TAG_FIELD_PREFIX):
            values = meta.get(field, [])
            if isinstance(values, list):
                current_nodes.update(str(value) for value in values if value)
        entry_semantic_nodes.append((rel, entry_id, current_nodes))
        for node_id in current_nodes:
            status_config = overrides.get(node_id, {}) or {}
            status = status_config.get("status", default_status)
            if status == "retired":
                errors.append(
                    f"[{rel}] 使用了 retired 标签: {node_id}; "
                    f"replacement={status_config.get('replacement') or '未指定'}"
                )
            elif status == "deprecated":
                warnings.append(
                    f"[{rel}] 仍在使用 deprecated 标签: {node_id}; "
                    f"replacement={status_config.get('replacement') or '未指定'}"
                )

    # P8 keeps concrete entry relationships separate from the concept graph.
    p8_errors = validate_entry_relations(entry_relations_doc, set(seen_ids))
    errors.extend(f"[ENTRY_RELATIONS] {message}" for message in p8_errors)

    # Conflicts are advisory, not hard errors: patchwork/mixed-material designs may be valid.
    for edge in relations_doc.get("relations", []) or []:
        relation_config = relation_types.get(edge.get("type"), {})
        if edge.get("type") != "conflicts_with" or not relation_config.get("symmetric"):
            continue
        source, target = edge.get("source"), edge.get("target")
        for rel, entry_id, values in entry_semantic_nodes:
            if source in values and target in values:
                warnings.append(
                    f"[{rel}] {entry_id} 同时使用冲突提示标签 {source} + {target}: "
                    f"{edge.get('rationale', '')}"
                )

    print(f"  -> P8 词条关系: {len(entry_relations_doc.get('relations', []) or [])} | 关系类型: {len(entry_relations_doc.get('relation_types', {}) or {})}")
    registered_facet_count = sum(len(values) for values in registered_facets.values())
    print(
        f"已扫描词条: {len(md_files)} 个 | Draft: 2020-12 | "
        f"旧目录分类: {len(categories)} | 标签: {len(registered_tags)} | "
        f"三维分类值: {registered_facet_count} | 结构标签: {sum(len(x) for x in registered_structure_tags.values())}"
    )
    relation_edges = relations_doc.get("relations", []) or []
    needs_review_edges = sum(1 for edge in relation_edges if edge.get("review_status") == "needs_review")
    print(f"  -> P3 语义别名: {len(explicit_aliases)} | 关系边: {len(relation_edges)} | 待审核关系: {needs_review_edges} | 生命周期覆盖: {len(overrides)}")
    if warnings:
        print(f"\nWARNINGS: {len(warnings)} 条人工复核提示:")
        for warning in warnings:
            print("  -", warning)
    if errors:
        print(f"\nFAILED: 发现 {len(errors)} 个错误:")
        for error in errors:
            print("  -", error)
        sys.exit(1)

    print("PASS: 所有词条均通过 Draft 2020-12 Schema、注册表与 P3 语义关系校验。")


if __name__ == "__main__":
    main()
