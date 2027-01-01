#!/usr/bin/env python3
"""CLI for explainable semantic, faceted and graph-path retrieval."""
import argparse
import json
import sys
from pathlib import Path

from semantic_registry import (
    diagnose_query_aliases,
    find_relation_path,
    resolve_node_reference,
    semantic_search,
)

ROOT = Path(__file__).resolve().parent.parent
INDEX_PATH = ROOT / "dist" / "atlas_ai.json"


def main():
    parser = argparse.ArgumentParser(description="服装知识库：语义检索、组合筛选与关系路径查询")
    parser.add_argument("query", nargs="?", help="中文、日文、英文标签或自然语言关键词")
    parser.add_argument("--limit", type=int, default=10, help="最多返回几条结果（默认 10）")
    parser.add_argument("--no-expand-relations", action="store_true", help="只按直接别名命中检索")
    parser.add_argument("--category", help="兼容目录分类，例如 SWM")
    parser.add_argument("--form", action="append", default=[], help="服装形态 ID，可重复")
    parser.add_argument("--theme", action="append", default=[], help="风格主题 ID，可重复")
    parser.add_argument("--context", action="append", default=[], help="使用语境 ID，可重复")
    parser.add_argument("--structure-tag", action="append", default=[], help="P2 结构标签 ID，可重复")
    parser.add_argument("--tag", action="append", default=[], help="任意标签 ID，可重复")
    parser.add_argument("--material", action="append", default=[], help="材质标签 ID，可重复")
    parser.add_argument("--accessory", action="append", default=[], help="配件标签 ID，可重复")
    parser.add_argument("--state", action="append", default=[], help="状态标签 ID，可重复")
    parser.add_argument("--mode", choices=("AND", "OR"), default="AND", help="组合筛选逻辑")
    parser.add_argument("--path-from", help="关系路径起点：节点 ID 或唯一/多义别名")
    parser.add_argument("--path-to", help="关系路径终点：节点 ID 或唯一/多义别名")
    parser.add_argument("--max-depth", type=int, default=3, help="关系路径最大边数（默认 3）")
    args = parser.parse_args()

    if not INDEX_PATH.exists():
        parser.error(f"找不到索引：{INDEX_PATH}；请先运行 python3 scripts/build_index.py")
    payload = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
    registry = payload.get("semantic_registry", {})

    if bool(args.path_from) != bool(args.path_to):
        parser.error("--path-from 与 --path-to 必须同时提供")
    if args.path_from and args.path_to:
        starts = resolve_node_reference(args.path_from, registry)
        ends = resolve_node_reference(args.path_to, registry)
        paths = []
        for start in starts:
            for end in ends:
                path = find_relation_path(registry, start, end, max_depth=max(1, min(args.max_depth, 8)))
                if path:
                    paths.append(path)
        output = {
            "schema_version": payload.get("schema_version"),
            "path_from": args.path_from,
            "path_to": args.path_to,
            "resolved_from": starts,
            "resolved_to": ends,
            "paths": paths,
            "ambiguous_from": len(starts) > 1,
            "ambiguous_to": len(ends) > 1,
            "max_depth": args.max_depth,
        }
        print(json.dumps(output, ensure_ascii=False, indent=2))
        return

    if not args.query:
        parser.error("请提供 query，或同时提供 --path-from 与 --path-to")

    filters = {
        key: values for key, values in {
            "garment_forms": args.form,
            "style_themes": args.theme,
            "wearing_contexts": args.context,
            "tags_silhouette": [v for v in args.structure_tag if v.startswith("sil.")],
            "tags_opening": [v for v in args.structure_tag if v.startswith("opening.")],
            "tags_closure": [v for v in args.structure_tag if v.startswith("closure.")],
            "tags_connection": [v for v in args.structure_tag if v.startswith("connection.")],
            "tags_material": args.material,
            "tags_accessory": args.accessory,
            "tags_state": args.state,
            "tags_any": args.tag,
        }.items() if values
    }
    results = semantic_search(
        args.query,
        payload,
        limit=max(1, min(args.limit, 100)),
        expand_relations=not args.no_expand_relations,
        filters=filters,
        filter_mode=args.mode,
        category=args.category,
    )
    output = {
        "query": args.query,
        "schema_version": payload.get("schema_version"),
        "matched_results": len(results),
        "filters": filters,
        "filter_mode": args.mode,
        "query_diagnostics": {
            "ambiguous_aliases": diagnose_query_aliases(args.query, registry),
            "note": "多义别名保留全部候选；请使用组合筛选条件消歧。",
        },
        "results": results,
    }
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
