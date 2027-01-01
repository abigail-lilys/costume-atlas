#!/usr/bin/env python3
"""Idempotently project legacy tags_cut into canonical P2 structure tag fields."""
import re
import sys
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent
FIELD_ORDER = ("tags_silhouette", "tags_opening", "tags_closure", "tags_connection")


def main():
    registry = yaml.safe_load((ROOT / "schemas" / "tags.yaml").read_text(encoding="utf-8"))
    migrations = registry.get("legacy_cut_migrations", {})
    changed = 0
    for path in sorted((ROOT / "data").rglob("*.md")):
        original = path.read_text(encoding="utf-8")
        match = re.match(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|$)", original, re.S)
        if not match:
            raise SystemExit(f"缺少 Frontmatter: {path.relative_to(ROOT)}")
        meta = yaml.safe_load(match.group(1)) or {}
        projected = {field: list(meta.get(field, [])) for field in FIELD_ORDER}
        for legacy_id in meta.get("tags_cut", []):
            target = migrations.get(legacy_id)
            if not target:
                raise SystemExit(f"缺少迁移映射: {legacy_id} ({path.relative_to(ROOT)})")
            field, tag_id = target["field"], target["id"]
            if tag_id not in projected[field]:
                projected[field].append(tag_id)

        lines = match.group(1).splitlines()
        insertion = None
        for index, line in enumerate(lines):
            key = line.split(":", 1)[0].strip() if ":" in line else ""
            if key in FIELD_ORDER:
                values = projected[key]
                lines[index] = f"{key}: [{', '.join(values)}]"
            if key == "tags_cut":
                insertion = index + 1
        if insertion is None:
            raise SystemExit(f"缺少 tags_cut: {path.relative_to(ROOT)}")
        missing = [field for field in FIELD_ORDER if not any(line.startswith(field + ":") for line in lines)]
        for offset, field in enumerate(missing):
            lines.insert(insertion + offset, f"{field}: [{', '.join(projected[field])}]")
        updated = "---\n" + "\n".join(lines) + "\n---\n" + original[match.end():]
        if updated != original:
            path.write_text(updated, encoding="utf-8")
            changed += 1
    print(f"P2 结构标签迁移完成：{changed} 个词条文件更新。")


if __name__ == "__main__":
    main()
