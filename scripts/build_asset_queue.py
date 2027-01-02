#!/usr/bin/env python3
"""Create a production-ready task queue for missing costume reference images."""
from __future__ import annotations
import json
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "dist" / "asset_production_queue.json"
PROFILE_PATH = ROOT / "research" / "visual_direction_profiles.yaml"
OVERRIDE_PATH = ROOT / "research" / "asset_direction_overrides.yaml"
PILOT_SPEC_DIR = ROOT / "research" / "asset_pilots"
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


def load_visual_direction() -> tuple[dict, dict]:
    """Load editorial visual profiles and manually curated per-entry overrides."""
    profiles_doc = yaml.safe_load(PROFILE_PATH.read_text(encoding="utf-8")) or {}
    overrides_doc = yaml.safe_load(OVERRIDE_PATH.read_text(encoding="utf-8")) or {}
    profiles = profiles_doc.get("profiles", {})
    overrides = overrides_doc.get("entries", {})
    if not profiles or not overrides:
        raise ValueError("视觉方向配置缺少 profiles 或 entries。")
    for entry_id, direction in overrides.items():
        profile_id = direction.get("profile")
        if profile_id not in profiles:
            raise ValueError(f"{entry_id} 引用了未知视觉模式：{profile_id}")
        required = ("concept", "action", "phase", "camera", "anchors", "tension", "palette", "motif")
        missing = [key for key in required if not direction.get(key)]
        if missing:
            raise ValueError(f"{entry_id} 缺少视觉方向字段：{', '.join(missing)}")
    return profiles, overrides


def load_master_art_direction_specs() -> dict[str, dict]:
    """Load validated entry-specific master specs; these are briefs, never image assets."""
    specs: dict[str, dict] = {}
    if not PILOT_SPEC_DIR.exists():
        return specs
    for path in sorted(PILOT_SPEC_DIR.glob("*-master-art-direction.yaml")):
        doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        entry_id = str(doc.get("entry_id", "")).strip()
        if not entry_id:
            raise ValueError(f"{path.name} 缺少 entry_id。")
        if entry_id in specs:
            raise ValueError(f"重复的 master art direction：{entry_id}")
        required_paths = (
            ("spec_version",),
            ("status",),
            ("identity_lock", "character", "age"),
            ("identity_lock", "garment_identity", "exposure_level"),
            ("construction_lock", "collar_and_halter"),
            ("story_and_kinematics", "primary_action"),
            ("camera_and_composition", "primary_mode"),
            ("prompt", "zh"),
            ("prompt", "en"),
            ("prompt", "negative"),
            ("quality_gates", "required_visible_features"),
            ("quality_gates", "hard_failures"),
            ("provenance_and_status", "image_created"),
        )
        for parts in required_paths:
            value = doc
            for part in parts:
                value = value.get(part) if isinstance(value, dict) else None
            if value is None or value == "" or value == []:
                raise ValueError(f"{path.name} 缺少字段：{'.'.join(parts)}")
        if doc.get("status") != "master_spec_ready_image_pending":
            raise ValueError(f"{path.name} 状态必须为 master_spec_ready_image_pending。")
        age = doc.get("identity_lock", {}).get("character", {}).get("age")
        if not isinstance(age, int) or age < 18:
            raise ValueError(f"{path.name} 角色年龄必须是明确的成年整数。")
        if len(doc.get("quality_gates", {}).get("required_visible_features", [])) < 3:
            raise ValueError(f"{path.name} 至少需要 3 项 required_visible_features。")
        specs[entry_id] = doc
    return specs


def validate_master_spec_for_entry(entry_id: str, spec: dict, exposure_level: int) -> None:
    """Prevent a pilot spec from silently drifting from the entry's coverage policy."""
    if spec.get("entry_id") != entry_id:
        raise ValueError(f"master art direction entry_id 不匹配：{entry_id}")
    spec_exposure = spec.get("identity_lock", {}).get("garment_identity", {}).get("exposure_level")
    if spec_exposure != exposure_level:
        raise ValueError(
            f"{entry_id} master spec exposure_level={spec_exposure} 与词条 exposure_level={exposure_level} 不一致。"
        )
    if spec.get("provenance_and_status", {}).get("image_created") is not False:
        raise ValueError(f"{entry_id} master spec 不得把 brief 标记成已生成图像。")
    required = spec.get("quality_gates", {}).get("required_visible_features", [])
    if not 3 <= len(required) <= 7:
        raise ValueError(f"{entry_id} 的关键可见结构应为 3–7 项，当前为 {len(required)}。")


def build_art_direction(entry_id: str, exposure_level: int, profiles: dict, overrides: dict) -> dict:
    """Compile a structured, editable prompt blueprint. It is not an image or QC result."""
    if entry_id not in overrides:
        raise ValueError(f"缺少 {entry_id} 的人工视觉方向配置。")
    direction = overrides[entry_id]
    profile_id = direction["profile"]
    profile = profiles[profile_id]
    anchors = direction["anchors"]
    if not 3 <= len(anchors) <= 5:
        raise ValueError(f"{entry_id} 的 anchors 必须有 3–5 项，当前为 {len(anchors)}。")

    coverage = (
        "严格忠实词条的 exposure_level 与实际服装覆盖结构；高暴露词条不得被擅自增加遮挡或不透明内层，"
        "低暴露词条也不得擅自增加开口或减少覆盖。"
    )
    prompt_parts = [
        "原创日系二次元成人同人本时装图鉴插画，角色明确为成年虚构人物；成熟的成人主题时装编辑表达，"
        "具有鲜明角色气质、服装结构和身体—服装张力，不描绘露骨性行为。",
        f"视觉概念：{direction['concept']}",
        f"动作与阶段：{direction['action']}（{direction['phase']}）。",
        f"镜头：{direction['camera']}",
        f"画面模式：{profile['label']}。构图要求：{profile['composition']} 镜头要求：{profile['camera']}",
        f"必须准确可见的服装锚点：{'、'.join(anchors)}。",
        f"身体与服装关系：{direction['tension']}",
        f"次级运动：{direction.get('secondary_motion', '仅出现由主动作引起的轻微余势。')}",
        f"材质与光影：{profile['light']} 配色：{direction['palette']}",
        f"编辑设计：{profile['graphic_language']} 视觉母题：{direction['motif']}",
        f"视觉层级：{' → '.join(profile['hierarchy'])}。",
        coverage,
        "真实标题、编号与成人向标识在后期排版添加，插画层不要生成伪文字；预留不遮挡服装结构的边角位置。",
        "保证人体比例、关节、手足、服装接缝和连接件可信；主焦点清楚，背景低干扰，禁止结构与标签矛盾。",
    ]
    if exposure_level >= 4:
        prompt_parts.append(
            "该词条本身属于高暴露设计，按原始剪裁与暴露等级准确呈现；重点仍是可读的服装结构、真实锚点、"
            "边缘受力与材质表现，不要凭空添加或删除服装部件。"
        )
    else:
        prompt_parts.append("按词条原有覆盖程度呈现，不因成人主题自动提高暴露度。")

    negative_prompt = [
        "未成年、儿童化或年龄模糊角色",
        "露骨性行为或生殖器描绘",
        "擅自改变词条覆盖程度、开口、系带或闭合结构",
        "服装锚点缺失、错误连接、漂浮扣件或不连续带路",
        "无支撑的飞扬布料、随机褶皱、与动作相反的布料惯性",
        "错误人体比例、反关节、重复肢体、畸形手指或脚部",
        "图案和高光不服从布料曲面、纹理像平面贴纸",
        "无意义速度线、无因果强风、杂乱背景、伪文字、水印",
    ]
    return {
        "profile_id": profile_id,
        "profile_label": profile["label"],
        "concept": direction["concept"],
        "action": direction["action"],
        "action_phase": direction["phase"],
        "camera_direction": direction["camera"],
        "composition": profile["composition"],
        "camera_guidance": profile["camera"],
        "visual_hierarchy": profile["hierarchy"],
        "must_show_anchors": anchors,
        "body_garment_tension": direction["tension"],
        "secondary_motion": direction.get("secondary_motion", "仅保留由主动作引起的自然余势。"),
        "lighting": profile["light"],
        "palette": direction["palette"],
        "graphic_language": profile["graphic_language"],
        "visual_motif": direction["motif"],
        "profile_prompt_cues": profile["prompt_cues"],
        "positive_prompt_blueprint": "\n".join(prompt_parts),
        "negative_prompt_blueprint": negative_prompt,
        "distribution_mark_guidance": "若用于实际 R18 封面/目录/宣传页，按发布活动与平台规范在清楚可辨处标明成人向等级；内部图鉴资产由站点级成人提示承担，不让标识覆盖服装结构。",
        "typography_production_note": "标题、R18/成人向标记、版权和编号由排版阶段后置添加；不要让图像模型生成文字。",
        "reference_policy": "只分析公开参考中的构图机制；不得复制角色、签名画风、标题字样或整页版式。",
        "status": "brief_only_not_generated_or_reviewed",
    }


def main() -> int:
    tasks = []
    all_entries = []
    profiles, overrides = load_visual_direction()
    master_specs = load_master_art_direction_specs()
    seen_master_specs: set[str] = set()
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

        # 保留词条原文张力，不再做“去色气”改写
        anatomy = first_section_body(body, r"##\s*1\.\s*服装解构.*?\n")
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

        # 单帧优先展示规范结构锚点；兼容旧标签与全部标签仍完整保留在 tag_inventory。
        must_show = []
        for group in ("silhouette", "opening", "closure", "connection", "material", "accessory"):
            for value in tags.get(group, []):
                must_show.append({"dimension": group, "tag_id": value})
        for dimension, values in (
            ("garment_form", meta.get("garment_forms", [])),
            ("style_theme", meta.get("style_themes", [])),
        ):
            for value in values:
                must_show.append({"dimension": dimension, "tag_id": value})
        must_show = must_show[:5]

        exposure = meta.get("exposure_level", 3)
        try:
            exposure_n = int(exposure)
        except (TypeError, ValueError):
            exposure_n = 3

        # 高暴露词条允许更直接的身体-布料关系描述
        if exposure_n >= 4:
            coverage_constraints = [
                "角色必须明确为成年",
                "以服装结构与身体咬合关系为主",
                "允许高暴露、细带陷入、布料撑开与大面积肤色留白，但结构须与词条标签一致",
            ]
            instruction = (
                "以明确成年角色为默认。"
                "优先表现衣服如何咬住身体：细带/开叉陷入、布料被撑开、材质高光沿最鼓弧线。"
                "有同人本张力与身体感；忠实呈现词条已有结构，不得凭空添加与标签矛盾的构造。"
            )
        else:
            coverage_constraints = [
                "角色必须明确为成年",
                "以服装结构识别为主，姿态稳定可读"
            ]
            instruction = (
                "以明确成年角色、结构清晰的服装展示为默认。"
                "优先表现轮廓、剪裁与材质；可保留适度身体感与布料张力。"
                "忠实呈现词条已有结构，不得凭空添加与标签矛盾的构造。"
            )

        art_direction = build_art_direction(meta["id"], exposure_n, profiles, overrides)
        master_spec = master_specs.get(meta["id"])
        if master_spec is not None:
            validate_master_spec_for_entry(meta["id"], master_spec, exposure_n)
            seen_master_specs.add(meta["id"])

        task_brief = {
            "summary": meta.get("summary", ""),
            "garment_forms": meta.get("garment_forms", []),
            "style_themes": meta.get("style_themes", []),
            "wearing_contexts": meta.get("wearing_contexts", []),
            "exposure_level": exposure_n,
            "must_show_features": must_show,
            "tag_inventory": tag_inventory,
            "anatomy_notes": anatomy,
            "visual_notes": visual,
            "instruction": instruction,
            "coverage_constraints": coverage_constraints,
            "tension_checklist": [
                "锚定点、连接点与受力方向是否能从画面追溯",
                "是否按本词条的实际材质表现拉伸、压缩、悬垂或连续包覆",
                "皮肤压痕、布面绷紧或支撑痕迹是否适度且符合服装结构",
                "图案、纹理与高光是否随曲面和褶皱变化",
                "第一眼是否有明确主焦点，第二眼能否读懂服装结构",
            ],
            "art_direction": art_direction,
            "visual_qc_rubric": {
                "scale_per_dimension": "0-4",
                "maximum_score": 28,
                "minimum_total_score": 22,
                "minimum_dimension_scores": {
                    "garment_structure_fidelity": 3,
                    "body_garment_tension": 3,
                },
                "dimensions": [
                    {"id": "thumbnail_read", "label": "缩略图识别与主焦点"},
                    {"id": "concept_emotion_moment", "label": "概念、情绪与瞬间"},
                    {"id": "camera_composition_negative_space", "label": "镜头、构图与负形"},
                    {"id": "garment_structure_fidelity", "label": "剪影与词条结构忠实度"},
                    {"id": "body_garment_tension", "label": "身体—服装锚定与张力"},
                    {"id": "motion_material_physics", "label": "动作因果、布料物理与材质"},
                    {"id": "lighting_color_editorial_finish", "label": "光影、色彩与编辑完成度"},
                ],
                "hard_failures": [
                    "角色成年性不明确",
                    "关键服装结构与词条矛盾",
                    "人体、手足或关节严重错误",
                    "服装连接或受力关系不成立",
                    "关键识别结构丢失且无补充视图",
                    "可见水印或伪文字污染",
                    "创作者/生成来源、日期或许可信息缺失",
                ],
                "policy": "内部编辑 QC 提案，需由人工填写；生成 brief 不代表图片通过审核。",
            },
        }
        if master_spec is not None:
            # Keep the full machine-readable pilot spec alongside the generic queue blueprint.
            task_brief["master_art_direction"] = master_spec

        tasks.append({
            "task_id": f"IMG-{meta['id']}",
            "entry_id": meta["id"],
            "names": {
                "zh": meta.get("name_zh", ""),
                "ja": meta.get("name_ja", ""),
                "en": meta.get("name_en", ""),
            },
            "category": meta.get("category", ""),
            "source_entry": md.relative_to(ROOT).as_posix(),
            "expected_image_path": image_rel,
            "asset_status": "missing_not_created",
            "rights_status": "pending_source_and_license_review",
            "visual_review_status": "not_started",
            "brief": task_brief,
            "acceptance_checks": [
                "服装主轮廓清晰且与词条一致",
                "3–5 个关键结构特征可被观察到",
                "身体与布料咬合关系可读（勒痕/陷入/撑开，按词条暴露度）",
                "人体姿态、关节、手足与服装连接处结构可信",
                "材质光影与标签相符，背景不干扰轮廓",
                "无明显生成伪影、畸形、穿模或文字水印",
                "角色明确为成年",
                "已记录创作者/生成来源、日期、许可与衍生使用条件",
                "人工视觉审核通过后才标记为 complete",
            ],
            "provenance": {
                "creator_or_model": None,
                "created_at": None,
                "source_prompt_or_brief": None,
                "license": None,
                "reviewer": None,
                "reviewed_at": None,
            },
        })

    missing_ids = {entry_id for entry_id, exists in all_entries if not exists}
    unknown_specs = set(master_specs) - missing_ids
    if unknown_specs:
        raise ValueError(f"master art direction 必须只绑定缺图词条：{sorted(unknown_specs)}")
    total = len(all_entries)
    available = sum(1 for _, exists in all_entries if exists)
    payload = {
        "queue_version": "1.3.0",
        "total_entries": total,
        "images_available": available,
        "images_missing": len(tasks),
        "coverage_percent": round(available / total * 100, 1) if total else 0,
        "policy": (
            "仅统计真实存在且由词条引用的文件；任务项、提示词、预览和占位图不计为完成。"
            "brief 保留词条原文结构描述；1.2.0 增加按词条定制的编辑视觉方向、结构化 prompt blueprint 与 7 项人工 QC；"
            "1.3.0 支持附加经过校验的词条级 master art direction，仍不把制作 brief 计为图像资产。"
        ),
        "tasks": tasks,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"OK: {len(tasks)} image tasks | {available}/{total} assets available | "
        f"{payload['coverage_percent']}%"
    )
    print(f"  -> {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())