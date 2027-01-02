#!/usr/bin/env python3
"""Audit semantic alias collisions and relation-evidence governance."""
import json
from pathlib import Path

import yaml

from semantic_registry import build_semantic_registry

ROOT = Path(__file__).resolve().parent.parent


def main():
    tags = yaml.safe_load((ROOT / "schemas" / "tags.yaml").read_text(encoding="utf-8"))
    facets = yaml.safe_load((ROOT / "schemas" / "facets.yaml").read_text(encoding="utf-8"))
    relations = yaml.safe_load((ROOT / "schemas" / "relations.yaml").read_text(encoding="utf-8"))
    registry = build_semantic_registry(tags, facets, relations)
    nodes = registry["nodes"]
    collisions = []
    for term, ids in registry["alias_collisions"].items():
        collisions.append({
            "term": term,
            "candidates": [
                {"id": node_id, "kind": nodes[node_id]["kind"], "label": nodes[node_id]["zh"] or node_id}
                for node_id in ids
            ],
            "assessment": "requires_context_or_typed_filter",
        })
    edges = relations.get("relations", []) or []
    report = {
        "nodes": len(nodes),
        "normalized_alias_terms": len(registry["alias_index"]),
        "ambiguous_alias_terms": len(collisions),
        "alias_collisions": collisions,
        "governed_aliases": len(tags.get("governance", {}).get("aliases", []) or []),
        "alias_review_status": registry.get("alias_review_summary", {}),
        "alias_lifecycle_status": registry.get("alias_status_summary", {}),
        "aliases_with_evidence_records": sum(
            1 for alias in (tags.get("governance", {}).get("aliases", []) or [])
            if alias.get("evidence_records")
        ),
        "aliases_missing_independent_evidence": sum(
            1 for alias in (tags.get("governance", {}).get("aliases", []) or [])
            if alias.get("review_status") == "needs_review" and not alias.get("evidence_records")
        ),
        "relation_edges": len(edges),
        "relations_with_evidence_records": sum(1 for edge in edges if edge.get("evidence_records")),
        "relations_missing_independent_evidence": sum(
            1 for edge in edges if edge.get("review_status") == "needs_review" and not edge.get("evidence_records")
        ),
        "relation_review_status": {
            status: sum(1 for edge in edges if edge.get("review_status") == status)
            for status in ("needs_review", "verified", "rejected", "missing")
        },
        "evidence_basis": {
            basis: sum(1 for edge in edges if edge.get("evidence_basis") == basis)
            for basis in ("editorial_hypothesis", "curatorial_definition", "corpus_observation", "external_source", "missing")
        },
        "limitations": [
            "Alias collisions are reported, not silently auto-resolved.",
            "Editorial hypotheses are not external evidence and remain marked needs_review.",
            "Aliases with needs_review remain queryable for compatibility but are not professionally verified.",
            "This audit performs structural consistency checks, not a human semantic truth review.",
        ],
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
