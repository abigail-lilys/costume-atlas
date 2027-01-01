#!/usr/bin/env python3
"""Validate entry frontmatter with JSON Schema Draft 2020-12 plus registry rules."""
import json
import re
import sys
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
SCHEMA_PATH = ROOT / "schemas" / "entry.schema.json"
TAGS_PATH = ROOT / "schemas" / "tags.yaml"
FACETS_PATH = ROOT / "schemas" / "facets.yaml"

# The frontmatter parser is shared with the index builder to avoid parser drift.
sys.path.insert(0, str(ROOT / "scripts"))
from build_index import parse_frontmatter  # noqa: E402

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

    return categories, registered_tags, registered_facets


def format_path(parts):
    return ".".join(str(part) for part in parts) if parts else "(root)"


def main():
    errors = []
    seen_ids = {}

    try:
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        categories, registered_tags, registered_facets = load_registries()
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

    registered_facet_count = sum(len(values) for values in registered_facets.values())
    print(
        f"已扫描词条: {len(md_files)} 个 | Draft: 2020-12 | "
        f"旧目录分类: {len(categories)} | 标签: {len(registered_tags)} | "
        f"三维分类值: {registered_facet_count}"
    )
    if errors:
        print(f"\nFAILED: 发现 {len(errors)} 个错误:")
        for error in errors:
            print("  -", error)
        sys.exit(1)

    print("PASS: 所有词条均通过 Draft 2020-12 Schema 与注册表校验。")


if __name__ == "__main__":
    main()
