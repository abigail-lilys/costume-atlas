#!/usr/bin/env python3
import json
import re
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
WEB_DATA_JS = ROOT / "web" / "data.js"
DIST_AI_JSON = ROOT / "dist" / "atlas_ai.json"

def parse_value(raw: str):
    raw = raw.strip()
    if raw.startswith("[") and raw.endswith("]"):
        inner = raw[1:-1].strip()
        if not inner:
            return []
        return [parse_value(item) for item in inner.split(",")]
    if (raw.startswith('"') and raw.endswith('"')) or (raw.startswith("'") and raw.endswith("'")):
        return raw[1:-1]
    if re.fullmatch(r"-?\d+", raw):
        return int(raw)
    if raw.lower() == "true":
        return True
    if raw.lower() == "false":
        return False
    return raw

def parse_frontmatter(text: str):
    if not text.startswith("---"):
        return {}, text
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}, text
    fm_raw, body = parts[1].strip(), parts[2].strip()
    meta = {}
    current_list_key = None
    for line in fm_raw.splitlines():
        if not line.strip() or line.strip().startswith("#"):
            continue
        if line.lstrip().startswith("- ") and current_list_key:
            meta[current_list_key].append(parse_value(line.lstrip()[2:]))
            continue
        if ":" in line:
            key, val = line.split(":", 1)
            key = key.strip()
            val = val.strip()
            if val == "":
                meta[key] = []
                current_list_key = key
            else:
                meta[key] = parse_value(val)
                current_list_key = None
    return meta, body

def validate_entry(entry: dict, file_path: Path):
    errors = []
    required = [
        "id", "name_zh", "name_ja", "name_en", "category",
        "exposure_level", "tags_cut", "tags_material",
        "tags_accessory", "tags_state", "danbooru_tags"
    ]
    for r in required:
        if r not in entry:
            errors.append(f"缺少必填字段: {r}")
    if "id" in entry and not re.fullmatch(r"[A-Z]{3}-\d{2,3}", str(entry["id"])):
        errors.append(f"ID 格式不符合规范 (如 ANI-01): {entry['id']}")
    if "exposure_level" in entry and not (1 <= int(entry["exposure_level"]) <= 5):
        errors.append(f"exposure_level 必须在 1~5 之间: {entry['exposure_level']}")
    return [f"[{file_path.name}] {e}" for e in errors]

def main():
    entries = []
    all_errors = []
    if DATA_DIR.exists():
        for md_file in sorted(DATA_DIR.rglob("*.md")):
            content = md_file.read_text(encoding="utf-8")
            meta, body = parse_frontmatter(content)
            if not meta:
                continue
            meta["source_file"] = str(md_file.relative_to(ROOT)).replace("\\", "/")
            meta["body_markdown"] = body
            meta["search_blob"] = " ".join([
                str(meta.get("id", "")),
                str(meta.get("name_zh", "")),
                str(meta.get("name_ja", "")),
                str(meta.get("name_en", "")),
                " ".join(meta.get("aliases", [])),
                " ".join(meta.get("danbooru_tags", [])),
                str(meta.get("summary", "")),
            ]).lower()
            all_errors.extend(validate_entry(meta, md_file))
            entries.append(meta)

    payload = {
        "schema_version": "2.0.0",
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
    if all_errors:
        print("\n校验警告:")
        for err in all_errors:
            print("  -", err)

if __name__ == "__main__":
    main()
