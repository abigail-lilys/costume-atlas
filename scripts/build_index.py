#!/usr/bin/env python3
import json
import re
import subprocess
import sys
from pathlib import Path

import yaml
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from semantic_registry import build_semantic_registry, entry_semantics  # noqa: E402
from entry_relations import build_entry_relation_index  # noqa: E402

DATA_DIR = ROOT / "data"
WEB_DATA_JS = ROOT / "web" / "data.js"
DIST_AI_JSON = ROOT / "dist" / "atlas_ai.json"
FACETS_PATH = ROOT / "schemas" / "facets.yaml"
TAGS_PATH = ROOT / "schemas" / "tags.yaml"
RELATIONS_PATH = ROOT / "schemas" / "relations.yaml"
ENTRY_RELATIONS_PATH = ROOT / "schemas" / "entry_relations.yaml"

SEARCH_TAG_FIELDS = (
    "tags_cut",
    "tags_silhouette",
    "tags_opening",
    "tags_closure",
    "tags_connection",
    "tags_material",
    "tags_accessory",
    "tags_state",
)

SEARCH_FACET_FIELDS = (
    "garment_forms",
    "style_themes",
    "wearing_contexts",
)

def parse_frontmatter(text: str):
    """Parse Markdown YAML frontmatter with a real YAML parser.

    Keeping this parser shared by validation and indexing prevents the two stages
    from interpreting the same entry differently.
    """
    match = re.match(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|$)", text, re.S)
    if not match:
        return {}, text
    meta = yaml.safe_load(match.group(1))
    if meta is None:
        meta = {}
    if not isinstance(meta, dict):
        return {}, text[match.end():]
    return meta, text[match.end():].strip()

def build_search_blob(meta: dict) -> str:
    """Build a case-insensitive search string including every normalized tag."""
    terms = [
        str(meta.get("id", "")),
        str(meta.get("name_zh", "")),
        str(meta.get("name_ja", "")),
        str(meta.get("name_en", "")),
        str(meta.get("category", "")),
        str(meta.get("subtype", "")),
        " ".join(str(value) for value in meta.get("aliases", []) if value),
        " ".join(str(value) for value in meta.get("danbooru_tags", []) if value),
        str(meta.get("summary", "")),
        " ".join(str(value) for value in meta.get("semantic_terms", []) if value),
        " ".join(str(value) for value in meta.get("semantic_descriptions", []) if value),
    ]
    for field in (*SEARCH_TAG_FIELDS, *SEARCH_FACET_FIELDS):
        values = meta.get(field, [])
        if isinstance(values, list):
            terms.extend(str(value) for value in values if value)
    return " ".join(term for term in terms if term).lower()

def ensure_validation_passes() -> None:
    """Run the authoritative validator before touching generated indexes."""
    validator = ROOT / "scripts" / "validate.py"
    result = subprocess.run(
        [sys.executable, str(validator)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    if result.stdout:
        sys.stdout.write(result.stdout)
        sys.stdout.flush()
    if result.stderr:
        sys.stderr.write(result.stderr)
        sys.stderr.flush()
    if result.returncode != 0:
        print("ERROR: 校验未通过，已中止索引构建；现有索引文件未改动。")
        raise SystemExit(result.returncode or 1)

def main():
    ensure_validation_passes()
    facets_doc = yaml.safe_load(FACETS_PATH.read_text(encoding="utf-8"))
    tags_doc = yaml.safe_load(TAGS_PATH.read_text(encoding="utf-8"))
    relations_doc = yaml.safe_load(RELATIONS_PATH.read_text(encoding="utf-8"))
    semantic_registry = build_semantic_registry(tags_doc, facets_doc, relations_doc)

    entries = []
    if DATA_DIR.exists():
        for md_file in sorted(DATA_DIR.rglob("*.md")):
            content = md_file.read_text(encoding="utf-8")
            meta, body = parse_frontmatter(content)
            if not meta:
                continue
            meta["source_file"] = str(md_file.relative_to(ROOT)).replace("\\", "/")
            meta["body_markdown"] = body
            node_ids, semantic_terms, semantic_descriptions = entry_semantics(meta, semantic_registry)
            meta["semantic_node_ids"] = node_ids
            meta["semantic_terms"] = semantic_terms
            meta["semantic_descriptions"] = semantic_descriptions
            meta["search_blob"] = build_search_blob(meta)
            entries.append(meta)

    entry_relations_doc = yaml.safe_load(ENTRY_RELATIONS_PATH.read_text(encoding="utf-8"))
    entry_relation_index = build_entry_relation_index(entry_relations_doc, entries)

    facet_definitions = {
        field: config.get("items", [])
        for field, config in facets_doc.get("dimensions", {}).items()
    }
    tag_definitions = {
        "tags_cut": tags_doc.get("dimensions", {}).get("cut", {}).get("items", []),
        "tags_material": tags_doc.get("dimensions", {}).get("material", {}).get("items", []),
        "tags_accessory": tags_doc.get("dimensions", {}).get("accessory", {}).get("items", []),
        "tags_state": tags_doc.get("dimensions", {}).get("state", {}).get("items", []),
    }
    for dimension in tags_doc.get("structure_dimensions", {}).values():
        field = dimension.get("field")
        if field:
            tag_definitions[field] = dimension.get("items", [])

    payload = {
        "schema_version": "3.5.0",
        "registry_versions": {
            "entry_schema": "3.1.0",
            "structure_tags": str(tags_doc.get("structure_version", "unknown")),
            "tag_migrations": str(tags_doc.get("migrations_version", "unknown")),
            "facets": str(facets_doc.get("version", "unknown")),
            "legacy_tags": str(tags_doc.get("version", "unknown")),
            "semantic_governance": semantic_registry["version"],
            "relations": semantic_registry["relation_version"],
            "alias_evidence_governance": "1.0.0",
            "entry_relations": entry_relation_index["version"],
        },
        "facet_definitions": facet_definitions,
        "tag_definitions": tag_definitions,
        "semantic_registry": semantic_registry,
        "entry_relations": entry_relation_index,
        "retrieval": {
            "method": "alias-aware-lexical-plus-faceted-filters-plus-explainable-graph-paths",
            "supported_filters": [
                "garment_forms", "style_themes", "wearing_contexts",
                "tags_silhouette", "tags_opening", "tags_closure", "tags_connection",
                "tags_cut", "tags_material", "tags_accessory", "tags_state", "category",
            ],
            "filter_modes": ["AND", "OR"],
            "graph_path_max_depth_default": 3,
            "evaluation": {
                "cases_file": "eval/retrieval_cases.json",
                "runner": "scripts/evaluate_retrieval.py",
                "metrics": ["top1_accuracy", "recall_at_k", "success_at_k", "mrr_at_10", "negative_no_hit_accuracy"],
                "scope": "internal_curated_regression_set_not_external_gold_standard",
            },
            "alias_governance": {
                "version": semantic_registry["version"],
                "explicit_alias_count": len(tags_doc.get("governance", {}).get("aliases", []) or []),
                "review_status": semantic_registry["alias_review_summary"],
                "lifecycle_status": semantic_registry["alias_status_summary"],
                "policy": "needs_review aliases remain searchable but must not be described as professionally verified; retired aliases are excluded from live resolution.",
            },
            "relation_evidence": {
                "version": semantic_registry["relation_version"],
                "review_status": {
                    status: sum(1 for edge in semantic_registry["relations"] if edge.get("review_status") == status)
                    for status in ("needs_review", "verified", "rejected")
                },
                "policy": "verified/rejected relations require reviewer metadata and provenance evidence records.",
            },
            "vector_adapter": {
                "available": False,
                "contract": "scripts/retrieval_backends.py::VectorSearchBackend",
                "embeddings_included": False,
                "provider": None,
                "note": "Provider-neutral injection point only; deterministic ontology retrieval remains the offline baseline.",
            },
            "note": "Deterministic alias/lexical retrieval with multi-facet filters and explainable graph paths; no embeddings are bundled.",
        },
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_entries": len(entries),
        "entries": entries,
    }

    DIST_AI_JSON.parent.mkdir(parents=True, exist_ok=True)
    DIST_AI_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    WEB_DATA_JS.parent.mkdir(parents=True, exist_ok=True)
    WEB_DATA_JS.write_text(
        "window.ATLAS_DATA = " + json.dumps(payload, ensure_ascii=False, indent=2) + ";\n",
        encoding="utf-8",
    )

    print(f"OK: 已构建 {len(entries)} 个词条")
    print(f"  -> AI 索引: {DIST_AI_JSON}")
    print(f"  -> Web 数据: {WEB_DATA_JS}")
    print(f"  -> 语义节点: {len(semantic_registry['nodes'])} | 别名索引: {len(semantic_registry['alias_index'])} | 多义别名: {len(semantic_registry['alias_collisions'])} | 概念关系边: {len(semantic_registry['relations'])}")
    print(f"  -> P8 词条关系边: {entry_relation_index['summary']['total']} | 待审核: {entry_relation_index['summary']['needs_review']}")

if __name__ == "__main__":
    main()
