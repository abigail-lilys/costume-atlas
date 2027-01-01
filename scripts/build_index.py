#!/usr/bin/env python3
import json
import re
import subprocess
import sys
from pathlib import Path

import yaml
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
WEB_DATA_JS = ROOT / "web" / "data.js"
DIST_AI_JSON = ROOT / "dist" / "atlas_ai.json"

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
    ]
    for field in (*SEARCH_TAG_FIELDS, *SEARCH_FACET_FIELDS):
        values = meta.get(field, [])
        if isinstance(values, list):
            terms.extend(str(value) for value in values if value)
    return " ".join(term for term in terms if term).lower()

def ensure_validation_passes() -> None:
    """Run the authoritative validator before touching generated indexes."""
    validator = ROOT / "scripts" / "validate.py"
    result = subprocess.run([sys.executable, str(validator)], cwd=ROOT, check=False)
    if result.returncode != 0:
        print("ERROR: 校验未通过，已中止索引构建；现有索引文件未改动。")
        raise SystemExit(result.returncode or 1)

def main():
    ensure_validation_passes()
    entries = []
    if DATA_DIR.exists():
        for md_file in sorted(DATA_DIR.rglob("*.md")):
            content = md_file.read_text(encoding="utf-8")
            meta, body = parse_frontmatter(content)
            if not meta:
                continue
            meta["source_file"] = str(md_file.relative_to(ROOT)).replace("\\", "/")
            meta["body_markdown"] = body
            meta["search_blob"] = build_search_blob(meta)
            entries.append(meta)

    facets_doc = yaml.safe_load((ROOT / "schemas" / "facets.yaml").read_text(encoding="utf-8"))
    tags_doc = yaml.safe_load((ROOT / "schemas" / "tags.yaml").read_text(encoding="utf-8"))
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
        "schema_version": "3.1.0",
        "registry_versions": {
            "entry_schema": "3.1.0",
            "structure_tags": str(tags_doc.get("structure_version", "unknown")),
            "tag_migrations": str(tags_doc.get("migrations_version", "unknown")),
            "facets": str(facets_doc.get("version", "unknown")),
            "legacy_tags": str(tags_doc.get("version", "unknown")),
        },
        "facet_definitions": facet_definitions,
        "tag_definitions": tag_definitions,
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

if __name__ == "__main__":
    main()
