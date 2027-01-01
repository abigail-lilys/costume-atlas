#!/usr/bin/env python3
"""Explainable semantic search over the generated Costume Atlas AI index."""
import argparse
import json
from pathlib import Path

from semantic_registry import semantic_search

ROOT = Path(__file__).resolve().parent.parent
INDEX_PATH = ROOT / "dist" / "atlas_ai.json"


def main():
    parser = argparse.ArgumentParser(description="别名与关系图扩展的服装知识检索")
    parser.add_argument("query", help="中文、日文、英文标签或自然语言关键词")
    parser.add_argument("--limit", type=int, default=10, help="最多返回几条结果（默认 10）")
    parser.add_argument("--no-expand-relations", action="store_true", help="只按直接别名命中检索")
    args = parser.parse_args()

    if not INDEX_PATH.exists():
        parser.error(f"找不到索引：{INDEX_PATH}；请先运行 python3 scripts/build_index.py")
    payload = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
    results = semantic_search(
        args.query,
        payload,
        limit=max(1, min(args.limit, 100)),
        expand_relations=not args.no_expand_relations,
    )
    output = {
        "query": args.query,
        "schema_version": payload.get("schema_version"),
        "matched_results": len(results),
        "results": results,
    }
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
