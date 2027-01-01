#!/usr/bin/env python3
"""
本地图片资产体检脚本（纯 Python 标准库）
用法:
  python3 scripts/audit_images.py          # 输出体检报告
  python3 scripts/audit_images.py --mkdir  # 顺便创建缺失的 images/<分类目录>
"""
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
IMAGES_DIR = ROOT / "images"
TAGS_YAML = ROOT / "schemas" / "tags.yaml"
IMAGE_EXTS = {".webp", ".png", ".jpg", ".jpeg", ".gif"}

sys.path.insert(0, str(ROOT / "scripts"))
from build_index import parse_frontmatter

def get_cat_dirs():
    text = TAGS_YAML.read_text(encoding="utf-8") if TAGS_YAML.exists() else ""
    pairs = re.findall(r"-\s*id:\s*([A-Z]{3})\s*\n\s*dir:\s*([0-9a-z\-]+)", text)
    return dict(pairs)

def main():
    cat_dirs = get_cat_dirs()
    if "--mkdir" in sys.argv:
        for d in cat_dirs.values():
            (IMAGES_DIR / d).mkdir(parents=True, exist_ok=True)
        print(f"OK: 已在 {IMAGES_DIR} 下创建/确认 {len(cat_dirs)} 个分类目录。")

    entries = []
    referenced_paths = set()
    cat_total = defaultdict(int)
    cat_have = defaultdict(int)
    missing = []

    if DATA_DIR.exists():
        for md in sorted(DATA_DIR.rglob("*.md")):
            meta, _ = parse_frontmatter(md.read_text(encoding="utf-8"))
            if not meta or "id" not in meta:
                continue
            eid = meta["id"]
            cat = meta.get("category", "UNK")
            img_rel = meta.get("image_path", "")
            # image_path 在词条中以 ../images/... 形式指向根目录下的 images/
            resolved = (ROOT / "web" / img_rel).resolve() if img_rel.startswith("..") else (ROOT / img_rel).resolve()
            entries.append((eid, cat, img_rel, resolved))
            cat_total[cat] += 1
            if img_rel and resolved.exists():
                cat_have[cat] += 1
                referenced_paths.add(resolved)
            else:
                missing.append((eid, meta.get("name_zh", ""), img_rel))

    # 扫描本地 images/ 里的孤儿图与非 WebP 文件
    orphans = []
    non_webp = []
    if IMAGES_DIR.exists():
        for f in sorted(IMAGES_DIR.rglob("*")):
            if not f.is_file() or f.name.startswith("."):
                continue
            if f.suffix.lower() not in IMAGE_EXTS:
                continue
            rf = f.resolve()
            if rf not in referenced_paths:
                orphans.append(f.relative_to(ROOT))
            if f.suffix.lower() != ".webp":
                non_webp.append(f.relative_to(ROOT))

    total = len(entries)
    have = sum(cat_have.values())
    pct = (have / total * 100) if total else 0

    print("=== 本地图片资产体检报告 ===")
    print(f"总体覆盖率: {have} / {total} ({pct:.1f}%)\n")
    print("分分类进度:")
    for cat in sorted(cat_total.keys()):
        t = cat_total[cat]
        h = cat_have[cat]
        bar = "#" * int(h / t * 10) + "-" * (10 - int(h / t * 10))
        print(f"  {cat} [{bar}] {h}/{t}")

    print(f"\n缺失配图 ({len(missing)}):")
    for eid, zh, path in missing:
        print(f"  - {eid} {zh}  -> 期望路径: {path}")

    print(f"\n孤儿图片 / 未被任何词条引用 ({len(orphans)}):")
    for p in orphans:
        print(f"  - {p}")

    if non_webp:
        print(f"\n格式建议（建议转为 .webp 减小体积）({len(non_webp)}):")
        for p in non_webp:
            print(f"  - {p}")

if __name__ == "__main__":
    main()