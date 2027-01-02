#!/usr/bin/env python3
"""Prepare blinded two-rater retrieval and visual review packs for P7.

The generated packs deliberately omit relevance labels and source entry IDs.
They are workflow templates, not expert judgments.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
import zipfile
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from build_index import parse_frontmatter  # noqa: E402
from semantic_registry import semantic_search  # noqa: E402

POSITIVE_SLICES = ("legacy_baseline", "ja_canonical_title", "zh_entry_alias")


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def stable_seed(text: str) -> int:
    return int(hashlib.sha256(text.encode("utf-8")).hexdigest()[:8], 16)


def select_cases(cases: list[dict[str, Any]], per_slice: int = 7) -> list[dict[str, Any]]:
    """Pick a balanced pilot: seven from each positive slice plus all negatives."""
    selected: list[dict[str, Any]] = []
    for slice_name in POSITIVE_SLICES:
        group = [c for c in cases if c.get("slice") == slice_name and not c.get("expected_empty")]
        if len(group) <= per_slice:
            chosen = list(group)
        else:
            rng = random.Random(stable_seed("P7-case-selection:" + slice_name))
            chosen = rng.sample(group, per_slice)
        selected.extend(chosen)

    negatives = [c for c in cases if c.get("expected_empty")]
    selected.extend(negatives)

    # Preserve at least one multi-relevant historical case to test broad intent.
    multi = next((c for c in cases if len(c.get("relevant_ids", [])) > 1), None)
    if multi and all(c.get("case_id") != multi.get("case_id") for c in selected):
        replace_idx = next((i for i, c in enumerate(selected) if c.get("slice") == "legacy_baseline"), None)
        if replace_idx is not None:
            selected[replace_idx] = multi

    # Stable order makes task identifiers and answer keys reproducible.
    order = {c.get("case_id"): i for i, c in enumerate(cases)}
    return sorted(selected, key=lambda c: order.get(c.get("case_id"), 10**9))


def make_card(entry: dict[str, Any]) -> dict[str, Any]:
    """Expose information reviewers need, but hide internal IDs and retrieval rank."""
    return {
        "name_zh": entry.get("name_zh", ""),
        "name_ja": entry.get("name_ja", ""),
        "name_en": entry.get("name_en", ""),
        "summary": entry.get("summary", ""),
        "garment_forms": entry.get("garment_forms", []),
        "style_themes": entry.get("style_themes", []),
        "wearing_contexts": entry.get("wearing_contexts", []),
        "structure_tags": {
            "silhouette": entry.get("tags_silhouette", []),
            "opening": entry.get("tags_opening", []),
            "closure": entry.get("tags_closure", []),
            "connection": entry.get("tags_connection", []),
        },
        "materials": entry.get("tags_material", []),
        "accessories": entry.get("tags_accessory", []),
    }


def build_retrieval_packs(root: Path = ROOT, per_slice: int = 7, top_k: int = 5, distractors: int = 3) -> dict[str, Any]:
    payload = read_json(root / "dist" / "atlas_ai.json")
    cases_doc = read_json(root / "eval" / "retrieval_cases.json")
    entries = {str(e["id"]): e for e in payload.get("entries", [])}
    selected = select_cases(cases_doc.get("cases", []), per_slice=per_slice)
    if not selected:
        raise ValueError("没有可用于盲标的评测案例")

    packs: dict[str, list[dict[str, Any]]] = {"A": [], "B": []}
    answer_key: dict[str, Any] = {}

    for n, case in enumerate(selected, start=1):
        query_id = f"P7-Q{n:03d}"
        relevant_ids = [str(x) for x in case.get("relevant_ids", [])]
        expected_empty = bool(case.get("expected_empty", False))
        results = semantic_search(
            str(case.get("query", "")), payload, limit=max(top_k, 10),
            filters=case.get("filters") or {},
            filter_mode=case.get("filter_mode", "AND"),
            category=case.get("category"),
        )
        ranked = [str(row.get("id")) for row in results if str(row.get("id")) in entries]
        candidate_ids = list(dict.fromkeys(ranked[:top_k]))
        # Include legacy reference positives in the blind candidate pool, without exposing them.
        for entry_id in relevant_ids:
            if entry_id in entries and entry_id not in candidate_ids:
                candidate_ids.append(entry_id)
        rng = random.Random(stable_seed("P7-pool:" + str(case.get("case_id"))))
        remaining = [entry_id for entry_id in sorted(entries) if entry_id not in candidate_ids]
        rng.shuffle(remaining)
        target_size = min(len(entries), top_k + distractors)
        candidate_ids.extend(remaining[:max(0, target_size - len(candidate_ids))])
        if not candidate_ids:
            raise ValueError(f"{case.get('case_id')} 未生成候选池")

        options: list[dict[str, Any]] = []
        option_to_entry: dict[str, str] = {}
        for index, entry_id in enumerate(candidate_ids, start=1):
            option_id = f"O{index:02d}"
            option_to_entry[option_id] = entry_id
            options.append({"option_id": option_id, "entry": make_card(entries[entry_id]),
                            "annotation": {"relevance": None, "confidence": None, "note": ""}})

        public_task = {
            "query_id": query_id,
            "query": str(case.get("query", "")),
            "intent": str(case.get("intent", "")),
            "query_language": str(case.get("query_language", "und")),
            "query_type": str(case.get("query_type", "unspecified")),
            "filters": case.get("filters") or {},
            "filter_mode": case.get("filter_mode", "AND"),
            "category_constraint": case.get("category"),
            "instructions": "请独立判断每个候选与查询意图的相关程度；不要猜测系统排序。",
            "candidates": options,
        }
        answer_key[query_id] = {
            "source_case_id": str(case.get("case_id")),
            "slice": str(case.get("slice", "unspecified")),
            "expected_empty": expected_empty,
            "reference_relevant_ids": sorted(relevant_ids),
            "option_to_entry_id": option_to_entry,
            "candidate_pool_note": "候选池由系统 top-k、历史参考正例（隐藏加入）和确定性干扰项组成；不覆盖全库，不能单独计算全库召回率。",
        }
        for annotator, seed_label in (("A", "P7-order-A"), ("B", "P7-order-B")):
            task_copy = json.loads(json.dumps(public_task, ensure_ascii=False))
            random.Random(stable_seed(seed_label + query_id)).shuffle(task_copy["candidates"])
            packs[annotator].append(task_copy)

    out_dir = root / "eval" / "p7" / "retrieval_blind"
    write_json(out_dir / "annotator_A.json", {
        "pack_version": "1.0.0", "pack_id": "P7-RETRIEVAL-DOUBLE-BLIND-01",
        "annotator": "A", "reviewer_id": None, "reviewed_at": None, "status": "unannotated_template", "rating_scale": {
            "0": "不相关", "1": "弱相关/仅主题接近", "2": "相关/满足查询的一部分核心意图", "3": "最佳匹配/完整满足主要意图"},
        "cases": packs["A"]})
    write_json(out_dir / "annotator_B.json", {
        "pack_version": "1.0.0", "pack_id": "P7-RETRIEVAL-DOUBLE-BLIND-01",
        "annotator": "B", "reviewer_id": None, "reviewed_at": None, "status": "unannotated_template", "rating_scale": {
            "0": "不相关", "1": "弱相关/仅主题接近", "2": "相关/满足查询的一部分核心意图", "3": "最佳匹配/完整满足主要意图"},
        "cases": packs["B"]})
    write_json(root / "eval" / "p7" / "private" / "answer_key.json", {
        "key_version": "1.0.0", "access": "project_maintainers_only_not_for_annotators", "cases": answer_key})
    return {"case_count": len(selected), "annotator_A_tasks": len(packs["A"]),
            "annotator_B_tasks": len(packs["B"]), "answer_key_items": len(answer_key),
            "positive_cases": sum(not c.get("expected_empty", False) for c in selected),
            "negative_cases": sum(bool(c.get("expected_empty", False)) for c in selected)}


def flatten_item_catalog(root: Path) -> dict[str, dict[str, Any]]:
    tags_doc = yaml.safe_load((root / "schemas" / "tags.yaml").read_text(encoding="utf-8"))
    facets_doc = yaml.safe_load((root / "schemas" / "facets.yaml").read_text(encoding="utf-8"))
    catalog: dict[str, dict[str, Any]] = {}
    for dim, section in tags_doc.get("dimensions", {}).items():
        for item in section.get("items", []):
            catalog[item["id"]] = {"id": item["id"], "zh": item.get("zh", ""), "ja": item.get("ja", ""),
                                   "en": item.get("en", ""), "definition": item.get("definition", ""),
                                   "visual_cues": item.get("visual_cues", []), "dimension": dim}
    for dim, section in tags_doc.get("structure_dimensions", {}).items():
        for item in section.get("items", []):
            catalog[item["id"]] = {"id": item["id"], "zh": item.get("zh", ""), "ja": item.get("ja", ""),
                                   "en": item.get("en", ""), "definition": item.get("description", ""),
                                   "visual_cues": item.get("visual_cues", []), "dimension": dim}
    for dim, section in facets_doc.get("dimensions", {}).items():
        for item in section.get("items", []):
            catalog[item["id"]] = {"id": item["id"], "zh": item.get("zh", ""), "ja": item.get("ja", ""),
                                   "en": item.get("en", ""), "definition": item.get("definition", ""),
                                   "visual_cues": [], "dimension": dim}
    return catalog


def build_visual_review_tasks(root: Path = ROOT) -> dict[str, Any]:
    catalog = flatten_item_catalog(root)
    task_rows = []
    available_rows = []
    review_fields = [
        "garment_forms", "style_themes", "tags_silhouette", "tags_opening", "tags_closure",
        "tags_connection", "tags_material", "tags_accessory", "tags_state",
    ]
    for md in sorted((root / "data").rglob("*.md")):
        meta, _ = parse_frontmatter(md.read_text(encoding="utf-8"))
        if not meta.get("id"):
            continue
        image_ref = str(meta.get("image_path", ""))
        if image_ref.startswith(".."):
            image_path = (root / "web" / image_ref).resolve()
        else:
            image_path = (root / image_ref).resolve()
        try:
            rel_image_path = image_path.relative_to(root).as_posix()
        except ValueError:
            rel_image_path = ""
        exists = bool(image_path.is_file())
        claims = []
        for field in review_fields:
            for tag_id in meta.get(field, []) or []:
                info = catalog.get(str(tag_id), {"id": str(tag_id), "zh": "", "ja": "", "en": "", "definition": "", "visual_cues": [], "dimension": field})
                claims.append({
                    "claim_id": f"{meta['id']}-C{len(claims)+1:03d}",
                    "source_field": field,
                    "value_id": str(tag_id),
                    "dimension": info["dimension"],
                    "label_zh": info.get("zh", ""), "label_ja": info.get("ja", ""), "label_en": info.get("en", ""),
                    "definition": info.get("definition", ""), "visual_cues": info.get("visual_cues", []),
                    "claim_origin": "existing_frontmatter_candidate_not_visual_truth",
                    "annotation": {"verdict": None, "confidence": None, "evidence_region": "", "note": ""},
                })
        row = {
            "task_id": f"VIS-{meta['id']}", "entry_id": meta["id"],
            "entry_names": {"zh": meta.get("name_zh", ""), "ja": meta.get("name_ja", ""), "en": meta.get("name_en", "")},
            "image_path": rel_image_path or None,
            "asset_status": "available_pending_visual_review" if exists else "blocked_missing_asset",
            "provenance_status": "pending_source_license_review",
            "image_sha256": hashlib.sha256(image_path.read_bytes()).hexdigest() if exists else None,
            "candidate_claims": claims,
            "instructions": "只判断图像中可见或可合理辨认的服装设计证据；无法由图像判断的语境/主题请选 not_assessable，不要从词条文字反推画面。",
        }
        task_rows.append(row)
        if exists:
            available_rows.append(row)

    return {
        "protocol_version": "1.0.0",
        "distribution_warning": "现有图片来源/许可仍待核验；视觉审阅包不得脱离项目授权流程向外分发图片。",
        "summary": {"entries": len(task_rows), "images_available": len(available_rows),
                    "images_missing": len(task_rows) - len(available_rows),
                    "available_visual_review_tasks": len(available_rows),
                    "candidate_claims_for_review": sum(len(x["candidate_claims"]) for x in available_rows)},
        "verdict_scale": {
            "visible": "图像中有明确可见证据",
            "not_visible": "图像构图完整且该特征明确不存在",
            "ambiguous": "有线索但无法可靠判定",
            "not_assessable": "图像角度、遮挡或媒介限制使其无法判断",
        },
        "tasks": task_rows,
    }


def create_retrieval_reviewer_exports(root: Path) -> None:
    """Export each annotator's retrieval pack separately; never include the answer key."""
    docs = root / "docs" / "P7_BLIND_REVIEW_AND_VISUAL_GROUNDING.md"
    for annotator in ("A", "B"):
        pack = root / "eval" / "p7" / "retrieval_blind" / f"annotator_{annotator}.json"
        output = root / "dist" / f"p7_retrieval_annotator_{annotator}.zip"
        output.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.write(pack, arcname="annotation_pack.json")
            if docs.is_file():
                archive.write(docs, arcname="review_protocol.md")


def write_visual_packs(root: Path, visual_doc: dict[str, Any]) -> None:
    available = [x for x in visual_doc["tasks"] if x["asset_status"] == "available_pending_visual_review"]
    for annotator, seed_label in (("A", "P7-visual-A"), ("B", "P7-visual-B")):
        rows = []
        for task in available:
            copy = json.loads(json.dumps(task, ensure_ascii=False))
            random.Random(stable_seed(seed_label + task["task_id"])).shuffle(copy["candidate_claims"])
            rows.append(copy)
        write_json(root / "eval" / "p7" / "visual_blind" / f"annotator_{annotator}.json", {
            "pack_version": "1.0.0", "pack_id": "P7-VISUAL-DOUBLE-BLIND-01", "annotator": annotator, "reviewer_id": None, "reviewed_at": None,
            "status": "unannotated_template", "verdict_scale": visual_doc["verdict_scale"], "tasks": rows})


def main() -> int:
    parser = argparse.ArgumentParser(description="生成 P7 双人盲标与图像结构审阅模板")
    parser.add_argument("--per-slice", type=int, default=7)
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--distractors", type=int, default=3)
    args = parser.parse_args()
    if args.per_slice < 1 or args.top_k < 1 or args.distractors < 0:
        parser.error("per-slice/top-k 必须为正数，distractors 不能小于 0")
    summary = build_retrieval_packs(ROOT, args.per_slice, args.top_k, args.distractors)
    visual_doc = build_visual_review_tasks(ROOT)
    write_json(ROOT / "research" / "visual_review_tasks.json", visual_doc)
    write_visual_packs(ROOT, visual_doc)
    create_retrieval_reviewer_exports(ROOT)
    print(json.dumps({"retrieval": summary, "visual": visual_doc["summary"]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
