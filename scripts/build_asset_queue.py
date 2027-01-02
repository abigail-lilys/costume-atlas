#!/usr/bin/env python3
"""Create a production-ready task queue for missing costume reference images."""
from __future__ import annotations
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "dist" / "asset_production_queue.json"
sys.path.insert(0, str(ROOT / "scripts"))
from build_index import parse_frontmatter


def resolve_image_path(value: str) -> Path:
    if not value:
        return Path()
    if value.startswith(".."):
        return (ROOT / "web" / value).resolve()
    return (ROOT / value).resolve()


def first_section_body(body: str, heading_pattern: str) -> str:
    match = re.search(heading_pattern + r"\s*(.*?)(?=\n## |\Z)", body, flags=re.S | re.I)
    return re.sub(r"\s+", " ", match.group(1)).strip() if match else ""


def main() -> int:
    tasks = []
    all_entries = []
    for md in sorted((ROOT / "data").rglob("*.md")):
        raw = md.read_text(encoding="utf-8")
        meta, body = parse_frontmatter(raw)
        if not meta or not meta.get("id"):
            continue
        image_rel = str(meta.get("image_path", ""))
        image = resolve_image_path(image_rel) if image_rel else None
        exists = bool(image and image.is_file())
        all_entries.append((meta["id"], exists))
        if exists:
            continue
        anatomy = first_section_body(body, r"##\s*1\.\s*服装解构.*?\n")
        # Translate legacy nude/near-nude descriptions into a non-explicit fashion brief.
        anatomy = anatomy.replace("全裸或极细连体绑带", "不透明贴身内层与装饰细带")
        anatomy = anatomy.replace("仅在关键部位保留小面积几何贴片或细带", "关键部位由不透明几何贴片与内层服装完整覆盖")
        visual = first_section_body(body, r"##\s*2\.\s*视觉与绘制要点.*?\n")
        tags = {
            "legacy_cut": meta.get("tags_cut", []),
            "silhouette": meta.get("tags_silhouette", []),
            "opening": meta.get("tags_opening", []),
            "closure": meta.get("tags_closure", []),
            "connection": meta.get("tags_connection", []),
            "material": meta.get("tags_material", []),
            "accessory": meta.get("tags_accessory", []),
            "state": meta.get("tags_state", []),
        }
        tag_inventory = [
            {"dimension": group, "tag_id": value}
            for group, values in tags.items() for value in values
        ]
        # Keep the visual brief focused: retain the complete tag inventory separately,
        # but select no more than five priority cues for a single frame.
        must_show = []
        for group, values in tags.items():
            for value in values:
                must_show.append({"dimension": group, "tag_id": value})
        for dimension, values in (("garment_form", meta.get("garment_forms", [])),
                                  ("style_theme", meta.get("style_themes", []))):
            for value in values:
                must_show.append({"dimension": dimension, "tag_id": value})
        must_show = must_show[:5]
        tasks.append({
            "task_id": f"IMG-{meta['id']}",
            "entry_id": meta["id"],
            "names": {"zh": meta.get("name_zh", ""), "ja": meta.get("name_ja", ""), "en": meta.get("name_en", "")},
            "category": meta.get("category", ""),
            "source_entry": md.relative_to(ROOT).as_posix(),
            "expected_image_path": image_rel,
            "asset_status": "missing_not_created",
            "rights_status": "pending_source_and_license_review",
            "visual_review_status": "not_started",
            "brief": {
                "summary": meta.get("summary", ""),
                "garment_forms": meta.get("garment_forms", []),
                "style_themes": meta.get("style_themes", []),
                "wearing_contexts": meta.get("wearing_contexts", []),
                "must_show_features": must_show,
                "tag_inventory": tag_inventory,
                "anatomy_notes": anatomy,
                "visual_notes": visual,
                "instruction": "以明确成年角色、非露骨、时装目录式服装展示为默认；忠实呈现词条已有结构，不得凭空添加与标签矛盾的构造。",
                "coverage_constraints": ["关键身体部位保持不透明服装覆盖", "不描绘裸体或露点", "采用中性时装展示姿态，不采用露骨性行为或性挑逗动作"]
            },
            "acceptance_checks": [
                "服装主轮廓清晰且与词条一致",
                "3–5 个关键结构特征可被观察到",
                "人体姿态、关节、手足与服装连接处结构可信",
                "材质光影与标签相符，背景不干扰轮廓",
                "无明显生成伪影、畸形、穿模或文字水印",
                "已记录创作者/生成来源、日期、许可与衍生使用条件",
                "人工视觉审核通过后才标记为 complete"
            ],
            "provenance": {
                "creator_or_model": None,
                "created_at": None,
                "source_prompt_or_brief": None,
                "license": None,
                "reviewer": None,
                "reviewed_at": None
            }
        })

    total = len(all_entries)
    available = sum(1 for _, exists in all_entries if exists)
    payload = {
        "queue_version": "1.0.0",
        "total_entries": total,
        "images_available": available,
        "images_missing": len(tasks),
        "coverage_percent": round(available / total * 100, 1) if total else 0,
        "policy": "仅统计真实存在且由词条引用的文件；任务项、提示词、预览和占位图不计为完成。",
        "tasks": tasks
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"OK: {len(tasks)} image tasks | {available}/{total} assets available | {payload['coverage_percent']}%")
    print(f"  -> {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
