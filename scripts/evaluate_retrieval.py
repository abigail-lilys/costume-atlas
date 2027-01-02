#!/usr/bin/env python3
"""Evaluate deterministic retrieval against the small, curated internal regression set."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from semantic_registry import semantic_search  # noqa: E402


def load_json(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"无法读取 JSON: {path}: {exc}") from exc


def evaluate(payload: dict[str, Any], cases_doc: dict[str, Any], limit: int = 10) -> dict[str, Any]:
    cases = cases_doc.get("cases", [])
    if not isinstance(cases, list) or not cases:
        raise ValueError("评测集 cases 必须是非空数组")
    known_ids = {str(entry.get("id")) for entry in payload.get("entries", [])}
    rows = []
    top1_hits = 0
    mrr_total = 0.0
    positive_case_count = 0
    negative_case_count = 0
    negative_correct = 0
    recall_totals = {k: 0.0 for k in (1, 3, 5, 10)}
    success_totals = {k: 0.0 for k in (1, 3, 5, 10)}
    slice_rows: dict[str, list[dict[str, Any]]] = {}

    for index, case in enumerate(cases, start=1):
        case_id = str(case.get("case_id", f"case-{index}"))
        query = str(case.get("query", "")).strip()
        relevant = {str(value) for value in case.get("relevant_ids", [])}
        expected_empty = bool(case.get("expected_empty", False))
        if not query or (not relevant and not expected_empty):
            raise ValueError(f"评测项 {case_id} 缺少 query/relevant_ids，或未声明 expected_empty")
        if expected_empty and relevant:
            raise ValueError(f"评测项 {case_id} 不能同时声明 expected_empty 与 relevant_ids")
        unknown = relevant - known_ids
        if unknown:
            raise ValueError(f"评测项 {case_id} 引用了未知词条 ID: {sorted(unknown)}")
        results = semantic_search(
            query,
            payload,
            limit=max(10, limit),
            filters=case.get("filters") or {},
            filter_mode=case.get("filter_mode", "AND"),
            category=case.get("category"),
        )
        ranked_ids = [str(row.get("id")) for row in results]
        if expected_empty:
            negative_case_count += 1
            negative_correct += int(not ranked_ids)
            first_rank = None
            reciprocal_rank = 0.0
            hit_at_1 = False
        else:
            positive_case_count += 1
            first_rank = next((rank for rank, value in enumerate(ranked_ids, start=1) if value in relevant), None)
            reciprocal_rank = 1.0 / first_rank if first_rank else 0.0
            hit_at_1 = bool(ranked_ids and ranked_ids[0] in relevant)
            top1_hits += int(hit_at_1)
            mrr_total += reciprocal_rank
            for k in recall_totals:
                found = set(ranked_ids[:k]) & relevant
                recall_totals[k] += len(found) / len(relevant)
                success_totals[k] += int(bool(found))
        row = {
            "case_id": case_id,
            "query": query,
            "relevant_ids": sorted(relevant),
            "expected_empty": expected_empty,
            "ranked_ids": ranked_ids[:limit],
            "first_relevant_rank": first_rank,
            "reciprocal_rank": round(reciprocal_rank, 6),
            "hit_at_1": bool(hit_at_1),
            "slice": str(case.get("slice", "unspecified")),
            "query_language": str(case.get("query_language", "unspecified")),
            "query_type": str(case.get("query_type", "unspecified")),
            "annotation_status": str(case.get("annotation_status", "unspecified")),
        }
        rows.append(row)
        slice_rows.setdefault(row["slice"], []).append(row)

    count = len(cases)
    denominator = max(1, positive_case_count)

    def summarize_rows(group: list[dict[str, Any]]) -> dict[str, Any]:
        positives = [item for item in group if not item["expected_empty"]]
        negatives = [item for item in group if item["expected_empty"]]
        pden = max(1, len(positives))
        top1 = (sum(bool(item["hit_at_1"]) for item in positives) / pden) if positives else None
        mrr = (sum(float(item["reciprocal_rank"]) for item in positives) / pden) if positives else None
        recall = {}
        for k in (1, 3, 5, 10):
            if not positives:
                recall[str(k)] = None
                continue
            total = 0.0
            for item in positives:
                relevant_ids = set(item["relevant_ids"])
                found = set(item["ranked_ids"][:k]) & relevant_ids
                total += len(found) / max(1, len(relevant_ids))
            recall[str(k)] = round(total / pden, 6)
        negative_accuracy = sum(not item["ranked_ids"] for item in negatives) / max(1, len(negatives))
        return {
            "case_count": len(group),
            "positive_case_count": len(positives),
            "negative_case_count": len(negatives),
            "top1_accuracy": round(top1, 6) if top1 is not None else None,
            "mrr_at_10": round(mrr, 6) if mrr is not None else None,
            "recall_at_k": recall,
            "negative_no_hit_accuracy": round(negative_accuracy, 6),
        }

    slice_metrics = {name: summarize_rows(group) for name, group in sorted(slice_rows.items())}
    metrics = {
        "case_count": count,
        "positive_case_count": positive_case_count,
        "negative_case_count": negative_case_count,
        "top1_accuracy": round(top1_hits / denominator, 6),
        "mrr_at_10": round(mrr_total / denominator, 6),
        "recall_at_k": {str(k): round(value / denominator, 6) for k, value in recall_totals.items()},
        "success_at_k": {str(k): round(value / denominator, 6) for k, value in success_totals.items()},
        "negative_no_hit_accuracy": round(negative_correct / max(1, negative_case_count), 6),
    }
    return {
        "evaluation_version": cases_doc.get("version", "unknown"),
        "index_schema_version": payload.get("schema_version"),
        "judgment_scope": cases_doc.get("judgment_scope", "unspecified"),
        "annotation_policy": cases_doc.get("annotation_policy", {}),
        "metrics": metrics,
        "slice_metrics": slice_metrics,
        "cases": rows,
        "limitations": [
            "这是基于当前 22 条词目元数据与合成负向控制构建的内部回归集，不是外部行业金标准。",
            "日文标题与中文别名案例并非独立专家标注，可能高估精确术语检索表现。",
            "此评测衡量确定性检索；尚未评估任何真实向量模型或线上用户行为。",
            "正式发布前仍需要多名服装/设计专业人员对查询意图与相关词条进行盲标。",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Costume Atlas 内部检索回归评测")
    parser.add_argument("--index", type=Path, default=ROOT / "dist" / "atlas_ai.json")
    parser.add_argument("--cases", type=Path, default=ROOT / "eval" / "retrieval_cases.json")
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--output", type=Path, help="可选：将完整报告写入 JSON 文件")
    args = parser.parse_args()
    if args.limit < 1 or args.limit > 100:
        parser.error("--limit 必须在 1 到 100 之间")
    try:
        report = evaluate(load_json(args.index), load_json(args.cases), limit=args.limit)
    except (ValueError, KeyError, TypeError) as exc:
        print(f"EVALUATION ERROR: {exc}")
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    thresholds = load_json(args.cases).get("metrics", {})
    actual = report["metrics"]
    failures = []
    if actual["positive_case_count"] < int(thresholds.get("minimum_positive_cases", 0)):
        failures.append("positive_case_count")
    if actual["negative_case_count"] < int(thresholds.get("minimum_negative_cases", 0)):
        failures.append("negative_case_count")
    if actual["mrr_at_10"] < float(thresholds.get("minimum_mrr_at_10", 0)):
        failures.append("mrr_at_10")
    if actual["recall_at_k"].get("5", 0) < float(thresholds.get("minimum_recall_at_5", 0)):
        failures.append("recall_at_5")
    if failures:
        print("FAIL: 未达到评测集门槛: " + ", ".join(failures))
        return 1
    print("PASS: 达到内部检索回归门槛（不代表外部专业金标准）。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
