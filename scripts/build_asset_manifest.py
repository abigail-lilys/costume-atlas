#!/usr/bin/env python3
"""Build a machine-readable inventory of costume entries and their image assets."""
import json
import sys
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT = ROOT / "dist" / "asset_manifest.json"
sys.path.insert(0, str(ROOT / "scripts"))
from build_index import parse_frontmatter


def resolve_image_path(value: str) -> Path:
    if not value:
        return Path()
    if value.startswith(".."):
        return (ROOT / "web" / value).resolve()
    return (ROOT / value).resolve()


def main():
    items = []
    for md in sorted(DATA_DIR.rglob("*.md")):
        meta, _ = parse_frontmatter(md.read_text(encoding="utf-8"))
        if not meta or not meta.get("id"):
            continue
        rel = str(meta.get("image_path", ""))
        image = resolve_image_path(rel) if rel else None
        exists = bool(image and image.is_file())
        items.append({
            "id": meta.get("id"),
            "name_zh": meta.get("name_zh", ""),
            "name_ja": meta.get("name_ja", ""),
            "name_en": meta.get("name_en", ""),
            "category": meta.get("category", ""),
            "subtype": meta.get("subtype", ""),
            "image_path": rel,
            "image_status": "available" if exists else "missing",
            "image_size_bytes": image.stat().st_size if exists else None,
            "tags_cut": meta.get("tags_cut", []),
            "tags_material": meta.get("tags_material", []),
            "tags_accessory": meta.get("tags_accessory", []),
            "tags_state": meta.get("tags_state", []),
            "source_file": md.relative_to(ROOT).as_posix(),
        })
    available = sum(x["image_status"] == "available" for x in items)
    payload = {
        "manifest_version": "1.0.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_entries": len(items),
        "images_available": available,
        "images_missing": len(items) - available,
        "coverage_percent": round(available / len(items) * 100, 1) if items else 0,
        "entries": items,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"OK: {len(items)} entries | {available}/{len(items)} images | {payload['coverage_percent']}%")
    print(f"  -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
