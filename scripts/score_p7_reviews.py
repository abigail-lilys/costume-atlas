#!/usr/bin/env python3
"""Score two independent P7 reviewer packs; never auto-approve knowledge records."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from typing import Any


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def cohen_kappa(a: list[Any], b: list[Any], categories: list[Any], weights: list[list[float]] | None = None) -> float | None:
    if not a or len(a) != len(b):
        return None
    n = len(a)
    index = {value: i for i, value in enumerate(categories)}
    matrix = [[0 for _ in categories] for _ in categories]
    for left, right in zip(a, b):
        if left not in index or right not in index:
            raise ValueError(f"未知标注类别: {left!r}/{right!r}")
        matrix[index[left]][index[right]] += 1
    row = [sum(line) for line in matrix]
    col = [sum(matrix[i][j] for i in range(len(categories))) for j in range(len(categories))]
    if weights is None:
        observed = sum(matrix[i][i] for i in range(len(categories))) / n
        expected = sum(row[i] * col[i] for i in range(len(categories))) / (n * n)
        if expected == 1:
            return 1.0 if observed == 1 else None
        return (observed - expected) / (1.0 - expected)
    observed_disagreement = 0.0
    expected_disagreement = 0.0
    for i in range(len(categories)):
        for j in range(len(categories)):
            disagreement = weights[i][j]
            observed_disagreement += disagreement * matrix[i][j] / n
            expected_disagreement += disagreement * row[i] * col[j] / (n * n)
    if expected_disagreement == 0:
        return 1.0 if observed_disagreement == 0 else None
    return 1.0 - observed_disagreement / expected_disagreement


def paired_records(pack_a: dict[str, Any], pack_b: dict[str, Any], kind: str):
    if pack_a.get("pack_id") != pack_b.get("pack_id"):
        raise ValueError("两份标注包 pack_id 不一致")
    if pack_a.get("annotator") == pack_b.get("annotator"):
        raise ValueError("两份标注包必须来自不同 annotator")
    key = "cases" if kind == "retrieval" else "tasks"
    rows_a = {x["query_id" if kind == "retrieval" else "task_id"]: x for x in pack_a.get(key, [])}
    rows_b = {x["query_id" if kind == "retrieval" else "task_id"]: x for x in pack_b.get(key, [])}
    if set(rows_a) != set(rows_b):
        raise ValueError("两份标注包任务集合不一致")
    records = []
    missing_a = missing_b = 0
    for task_id in sorted(rows_a):
        row_a, row_b = rows_a[task_id], rows_b[task_id]
        subkey = "candidates" if kind == "retrieval" else "candidate_claims"
        idkey = "option_id" if kind == "retrieval" else "claim_id"
        items_a = {x[idkey]: x for x in row_a.get(subkey, [])}
        items_b = {x[idkey]: x for x in row_b.get(subkey, [])}
        if set(items_a) != set(items_b):
            raise ValueError(f"{task_id} 两份候选项目不一致")
        for item_id in sorted(items_a):
            ann_key = "relevance" if kind == "retrieval" else "verdict"
            left = (items_a[item_id].get("annotation") or {}).get(ann_key)
            right = (items_b[item_id].get("annotation") or {}).get(ann_key)
            if left is None:
                missing_a += 1
            if right is None:
                missing_b += 1
            records.append({"task_id": task_id, "item_id": item_id, "a": left, "b": right})
    return records, missing_a, missing_b


def score(kind: str, pack_a: dict[str, Any], pack_b: dict[str, Any]) -> dict[str, Any]:
    records, missing_a, missing_b = paired_records(pack_a, pack_b, kind)
    complete = [r for r in records if r["a"] is not None and r["b"] is not None]
    a = [r["a"] for r in complete]
    b = [r["b"] for r in complete]
    exact = sum(x == y for x, y in zip(a, b)) / len(complete) if complete else None
    task_ids = sorted({r["task_id"] for r in records})
    task_agreement = []
    conflicts = []
    for task_id in task_ids:
        rows = [r for r in records if r["task_id"] == task_id]
        rated = [r for r in rows if r["a"] is not None and r["b"] is not None]
        agree = sum(r["a"] == r["b"] for r in rated)
        task_agreement.append({"task_id": task_id, "paired_items": len(rated),
                               "exact_agreement": round(agree / len(rated), 6) if rated else None})
        for r in rated:
            if r["a"] != r["b"]:
                conflicts.append({"task_id": task_id, "item_id": r["item_id"], "annotator_A": r["a"], "annotator_B": r["b"],
                                  "requires_adjudication": True})

    if kind == "retrieval":
        categories = [0, 1, 2, 3]
        weights = [[((i - j) ** 2 / 9.0) for j in range(4)] for i in range(4)]
        ordinal_kappa = cohen_kappa(a, b, categories, weights) if complete else None
        binary_a = [int(x >= 2) for x in a]
        binary_b = [int(x >= 2) for x in b]
        binary_kappa = cohen_kappa(binary_a, binary_b, [0, 1]) if complete else None
        summary = {
            "kind": "retrieval_relevance_0_to_3",
            "paired_candidate_count": len(complete),
            "candidate_count": len(records),
            "annotator_A_unrated": missing_a,
            "annotator_B_unrated": missing_b,
            "coverage_A": round(1 - missing_a / len(records), 6) if records else 0,
            "coverage_B": round(1 - missing_b / len(records), 6) if records else 0,
            "exact_agreement": round(exact, 6) if exact is not None else None,
            "quadratic_weighted_cohen_kappa_ordinal": round(ordinal_kappa, 6) if ordinal_kappa is not None else None,
            "cohen_kappa_binary_relevant_threshold_2": round(binary_kappa, 6) if binary_kappa is not None else None,
            "binary_relevance_threshold": 2,
        }
        consensus = [{"task_id": r["task_id"], "option_id": r["item_id"],
                      "agreed_rating": r["a"] if r["a"] == r["b"] and r["a"] is not None else None,
                      "status": "agreement" if r["a"] == r["b"] and r["a"] is not None else "needs_adjudication"}
                     for r in records]
    else:
        categories = ["visible", "not_visible", "ambiguous", "not_assessable"]
        kappa = cohen_kappa(a, b, categories) if complete else None
        summary = {
            "kind": "visual_claim_verdict",
            "paired_claim_count": len(complete),
            "claim_count": len(records),
            "annotator_A_unrated": missing_a,
            "annotator_B_unrated": missing_b,
            "coverage_A": round(1 - missing_a / len(records), 6) if records else 0,
            "coverage_B": round(1 - missing_b / len(records), 6) if records else 0,
            "exact_agreement": round(exact, 6) if exact is not None else None,
            "cohen_kappa_nominal": round(kappa, 6) if kappa is not None else None,
        }
        consensus = [{"task_id": r["task_id"], "claim_id": r["item_id"],
                      "agreed_verdict": r["a"] if r["a"] == r["b"] and r["a"] is not None else None,
                      "status": "agreement" if r["a"] == r["b"] and r["a"] is not None else "needs_adjudication"}
                     for r in records]

    return {
        "report_version": "1.0.0", "kind": kind,
        "pack_id": pack_a.get("pack_id"),
        "annotators": [pack_a.get("annotator"), pack_b.get("annotator")],
        "task_count": len(task_ids), "summary": summary,
        "task_agreement": task_agreement,
        "conflicts": conflicts,
        "consensus": consensus,
        "policy": [
            "本报告衡量两位审校人的一致性，不代表审校结论本身正确。",
            "空白标注视为缺失，不得自动转换为不相关或 not_visible。",
            "一致结果可作为候选共识；任何冲突必须人工裁决。",
            "本工具不会修改 tags.yaml、relations.yaml 或词条 Frontmatter。",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="计算 P7 双人标注一致性与冲突清单")
    parser.add_argument("--kind", choices=("retrieval", "visual"), required=True)
    parser.add_argument("--a", type=Path, required=True, help="审校人 A 已填写的 JSON")
    parser.add_argument("--b", type=Path, required=True, help="审校人 B 已填写的 JSON")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        report = score(args.kind, read_json(args.a), read_json(args.b))
    except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        print(f"SCORING ERROR: {exc}")
        return 2
    write_json(args.output, report)
    print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
    print(f"OK: {len(report['conflicts'])} items require adjudication -> {args.output}")
    return 0 if report["summary"].get("paired_candidate_count", report["summary"].get("paired_claim_count", 0)) > 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
