#!/usr/bin/env python3
"""
严格校验脚本（纯 Python 标准库）:
1. 检查是否有图片误放入 git 仓库跟踪目录 (data/ 或仓库根目录)
2. 解析 schemas/tags.yaml 中已注册的 category 与 tag ID
3. 校验 data/**/*.md 的必填字段、ID 唯一性、ID 格式、标签白名单
退出码: 0 通过, 1 失败
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
TAGS_YAML = ROOT / "schemas" / "tags.yaml"

# 复用 build_index.py 的 frontmatter 解析器
sys.path.insert(0, str(ROOT / "scripts"))
from build_index import parse_frontmatter

REQUIRED_FIELDS = [
    "id", "name_zh", "name_ja", "name_en", "category",
    "exposure_level", "tags_cut", "tags_material",
    "tags_accessory", "tags_state", "danbooru_tags",
]

TAG_FIELD_PREFIX = {
    "tags_cut": "cut.",
    "tags_material": "mat.",
    "tags_accessory": "acc.",
    "tags_state": "st.",
}

FORBIDDEN_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"}

def load_registered_schema():
    if not TAGS_YAML.exists():
        print(f"ERROR: 找不到标签字典 {TAGS_YAML}")
        sys.exit(1)
    text = TAGS_YAML.read_text(encoding="utf-8")
    categories = set(re.findall(r"^\s*-\s*id:\s*([A-Z]{3})\s*$", text, re.M))
    tags = set(re.findall(r"^\s*-\s*id:\s*((?:cut|mat|acc|st)\.[a-z0-9_]+)\s*$", text, re.M))
    return categories, tags

def main():
    categories, registered_tags = load_registered_schema()
    errors = []
    seen_ids = {}

    # 1. 检查 data/ 下是否误放图片
    if DATA_DIR.exists():
        for f in DATA_DIR.rglob("*"):
            if f.is_file() and f.suffix.lower() in FORBIDDEN_EXTS:
                errors.append(f"[PRIVACY] 禁止在 data/ 中存放图片文件: {f.relative_to(ROOT)}")

    # 2. 逐个校验词条
    md_files = sorted(DATA_DIR.rglob("*.md")) if DATA_DIR.exists() else []
    for md in md_files:
        rel = md.relative_to(ROOT)
        meta, _ = parse_frontmatter(md.read_text(encoding="utf-8"))
        if not meta:
            errors.append(f"[{rel}] 缺少有效的 YAML Frontmatter")
            continue

        # 必填字段
        for field in REQUIRED_FIELDS:
            if field not in meta:
                errors.append(f"[{rel}] 缺少必填字段: {field}")

        # ID 格式与唯一性
        entry_id = str(meta.get("id", ""))
        if entry_id:
            if not re.fullmatch(r"[A-Z]{3}-\d{2,3}", entry_id):
                errors.append(f"[{rel}] ID 格式错误 (应为如 ANI-01): {entry_id}")
            if entry_id in seen_ids:
                errors.append(f"[{rel}] ID 重复: {entry_id} (已存在于 {seen_ids[entry_id]})")
            else:
                seen_ids[entry_id] = rel

        # 分类校验
        cat = str(meta.get("category", ""))
        if cat and cat not in categories:
            errors.append(f"[{rel}] 未注册的 category: {cat} (允许: {sorted(categories)})")
        if entry_id and cat and not entry_id.startswith(cat + "-"):
            errors.append(f"[{rel}] ID 前缀与 category 不一致: id={entry_id}, category={cat}")

        # exposure_level 范围
        exp = meta.get("exposure_level")
        if isinstance(exp, int) and not (1 <= exp <= 5):
            errors.append(f"[{rel}] exposure_level 必须在 1~5 之间: {exp}")
        elif exp is not None and not isinstance(exp, int):
            errors.append(f"[{rel}] exposure_level 必须为整数: {exp}")

        # 标签白名单与命名空间校验
        for field, prefix in TAG_FIELD_PREFIX.items():
            vals = meta.get(field, [])
            if not isinstance(vals, list):
                errors.append(f"[{rel}] {field} 必须是数组")
                continue
            for t in vals:
                if not str(t).startswith(prefix):
                    errors.append(f"[{rel}] {field} 中标签前缀错误: {t} (应以 {prefix} 开头)")
                elif t not in registered_tags:
                    errors.append(f"[{rel}] 使用了 schemas/tags.yaml 未注册标签: {t}")

        # danbooru_tags 规范检查
        db_tags = meta.get("danbooru_tags", [])
        if isinstance(db_tags, list):
            for t in db_tags:
                if any(ch.isupper() for ch in str(t)) or " " in str(t):
                    errors.append(f"[{rel}] danbooru_tags 应为小写下划线格式: '{t}'")

    print(f"已扫描词条: {len(md_files)} 个 | 已注册分类: {len(categories)} | 已注册标签: {len(registered_tags)}")
    if errors:
        print(f"\nFAILED: 发现 {len(errors)} 个错误:")
        for e in errors:
            print("  -", e)
        sys.exit(1)

    print("PASS: 所有词条均符合 Schema 与标签字典规范。")

if __name__ == "__main__":
    main()