#!/usr/bin/env python3
"""Expand the internal retrieval regression set with Japanese titles and Chinese aliases.

All new relevance judgments are provisionally derived from the project's own entry metadata;
this is not independent expert annotation.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from build_index import parse_frontmatter

OUT = ROOT / "eval" / "retrieval_cases.json"
BASELINE = ROOT / "eval" / "retrieval_cases_p5_baseline.json"


def main() -> int:
    original = json.loads(BASELINE.read_text(encoding="utf-8"))
    cases = [dict(item) for item in original.get("cases", [])]
    for item in cases:
        query = item.get("query", "")
        item.setdefault("slice", "legacy_baseline")
        item.setdefault("query_language", "en" if any("a" <= c.lower() <= "z" for c in query) else "zh")
        item.setdefault("query_type", "legacy_regression")
        item.setdefault("annotation_status", "provisional_internal_metadata")

    used_queries = {item["query"] for item in cases}
    entries = []
    for md in sorted((ROOT / "data").rglob("*.md")):
        meta, _ = parse_frontmatter(md.read_text(encoding="utf-8"))
        if meta and meta.get("id"):
            entries.append(meta)

    added = []
    for meta in entries:
        query = str(meta.get("name_ja", "")).strip()
        if query and query not in used_queries:
            added.append({
                "case_id": f"P6-JA-{meta['id']}",
                "query": query,
                "relevant_ids": [meta["id"]],
                "filters": {},
                "filter_mode": "AND",
                "category": None,
                "intent": f"日文规范名称识别：{meta['name_zh']}",
                "judgment_basis": "internal_entry_metadata",
                "slice": "ja_canonical_title",
                "query_language": "ja",
                "query_type": "canonical_title",
                "annotation_status": "provisional_internal_metadata",
                "case_origin": "entry_name_ja"
            })
            used_queries.add(query)

    for meta in entries:
        aliases = meta.get("aliases") or []
        if not aliases:
            continue
        query = str(aliases[0]).strip()
        if not query or query in used_queries:
            continue
        filters = {}
        if query == "乳牛纹泳装":
            filters = {"garment_forms": ["form.bikini"], "style_themes": ["theme.cow_print"]}
        elif query == "圆环泳装":
            filters = {"garment_forms": ["form.bikini"], "style_themes": ["theme.hardware_accent"]}
        added.append({
            "case_id": f"P6-ZH-{meta['id']}",
            "query": query,
            "relevant_ids": [meta["id"]],
            "filters": filters,
            "filter_mode": "AND",
            "category": None,
            "intent": f"中文项目别名识别：{meta['name_zh']}",
            "judgment_basis": "internal_entry_metadata",
            "slice": "zh_entry_alias",
            "query_language": "zh",
            "query_type": "governed_or_entry_alias",
            "annotation_status": "provisional_internal_metadata",
            "case_origin": "entry_alias_0"
        })
        used_queries.add(query)

    negative_queries = [
        "不存在的星际云纹袖套",
        "不存在的磁悬浮鱼鳞披风",
        "不存在的月面陶瓷羽织"
    ]
    for index, query in enumerate(negative_queries, start=1):
        if query in used_queries:
            continue
        added.append({
            "case_id": f"P6-NEG-{index:02d}",
            "query": query,
            "relevant_ids": [],
            "expected_empty": True,
            "filters": {},
            "filter_mode": "AND",
            "category": None,
            "intent": "负向无匹配控制案例",
            "judgment_basis": "synthetic_negative_control",
            "slice": "negative_unknown",
            "query_language": "zh",
            "query_type": "negative_control",
            "annotation_status": "synthetic_control_not_user_data",
            "case_origin": "synthetic_negative"
        })

    cases.extend(added)
    original["version"] = "2.0.0"
    original["description"] = "P6 扩充版内部回归集：保留 P5 基线，新增日文规范名称、中文条目别名和负向控制。相关性标签从本项目词条元数据派生，尚非独立专家标注或真实用户查询样本。"
    original["judgment_scope"] = "internal_entry_metadata_and_synthetic_negative_controls"
    original["annotation_policy"] = {
        "expert_independent_annotation": False,
        "user_behavior_data": False,
        "new_case_count": len(added),
        "new_case_origins": ["entry_name_ja", "entry_alias_0", "synthetic_negative"],
        "limitations": [
            "精确日文名称和词条别名较多，可能高估真实口语查询表现。",
            "相关词条 ID 由当前项目自身的 Frontmatter 映射，仍需服装/设计专业人员独立判断。",
            "负向查询是合成控制项，不代表真实用户的误检分布。"
        ]
    }
    original["metrics"] = {
        "minimum_mrr_at_10": 0.90,
        "minimum_recall_at_5": 0.90,
        "minimum_positive_cases": 50,
        "minimum_negative_cases": 3
    }
    original["cases"] = cases
    OUT.write_text(json.dumps(original, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"OK: {len(cases)} total cases; added {len(added)}; positives={sum(bool(x.get('relevant_ids')) for x in cases)}; negatives={sum(bool(x.get('expected_empty')) for x in cases)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
