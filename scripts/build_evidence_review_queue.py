#!/usr/bin/env python3
"""Build an auditable human-review queue for governed aliases and semantic relations."""
from __future__ import annotations
import json
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "dist" / "evidence_review_queue.json"


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    tags = yaml.safe_load((ROOT / "schemas" / "tags.yaml").read_text(encoding="utf-8"))
    relations = yaml.safe_load((ROOT / "schemas" / "relations.yaml").read_text(encoding="utf-8"))
    source_doc = load_json(ROOT / "research" / "terminology_sources.json")
    assessments = load_json(ROOT / "research" / "terminology_candidate_assessments.json")
    source_ids = {item["source_id"] for item in source_doc.get("sources", [])}
    assessment_by_node = {item["node_id"]: item for item in assessments.get("assessments", [])}

    aliases = []
    for alias in tags.get("governance", {}).get("aliases", []) or []:
        target = str(alias.get("target", ""))
        assessment = assessment_by_node.get(target, {})
        candidates = [sid for sid in assessment.get("source_ids", []) if sid in source_ids]
        aliases.append({
            "queue_id": f"alias:{target}:{alias.get('locale', 'und')}:{alias.get('term', '')}",
            "record_type": "alias",
            "term": alias.get("term"),
            "locale": alias.get("locale", "und"),
            "target": target,
            "lifecycle_status": alias.get("status", "active"),
            "review_status": alias.get("review_status", "needs_review"),
            "evidence_basis": alias.get("evidence_basis", "editorial_hypothesis"),
            "existing_evidence_record_count": len(alias.get("evidence_records", []) or []),
            "evidence_gap": alias.get("evidence_gap", ""),
            "candidate_source_ids": candidates,
            "candidate_scope": assessment.get("candidate_scope", "尚未检索到可直接支持此别名的候选来源。"),
            "pending_questions": assessment.get("pending_questions", ["检索独立词典、专业教材或专家审核，并确认语义范围。"]),
            "next_action": "human_review_before_any_status_change",
        })

    edges = []
    for edge in relations.get("relations", []) or []:
        edges.append({
            "queue_id": f"relation:{edge.get('source')}:{edge.get('type')}:{edge.get('target')}",
            "record_type": "relation",
            "source": edge.get("source"),
            "relation_type": edge.get("type"),
            "target": edge.get("target"),
            "review_status": edge.get("review_status", "needs_review"),
            "evidence_basis": edge.get("evidence_basis", "editorial_hypothesis"),
            "existing_evidence_record_count": len(edge.get("evidence_records", []) or []),
            "evidence_gap": edge.get("evidence_gap", ""),
            "candidate_source_ids": [],
            "pending_questions": [
                "该关系描述的是定义关系、常见共现、包含关系还是设计判断？",
                "是否有直接来源支持关系本身，而不仅是两个端点术语各自存在？",
                "若只能由现有词条观察得到，应使用 corpus_observation 并记录样本范围；否则保持待审核。"
            ],
            "next_action": "human_review_relation_claim_and_source",
        })

    report = {
        "queue_version": "1.0.0",
        "source_registry_version": source_doc.get("registry_version"),
        "generated_from": ["schemas/tags.yaml", "schemas/relations.yaml", "research/terminology_sources.json", "research/terminology_candidate_assessments.json"],
        "summary": {
            "alias_items": len(aliases),
            "relation_items": len(edges),
            "total_review_items": len(aliases) + len(edges),
            "aliases_with_candidate_sources": sum(bool(x["candidate_source_ids"]) for x in aliases),
            "relations_with_candidate_sources": sum(bool(x["candidate_source_ids"]) for x in edges),
            "aliases_verified": sum(x["review_status"] == "verified" for x in aliases),
            "relations_verified": sum(x["review_status"] == "verified" for x in edges),
            "warning": "候选来源不是已验证证据。不得仅因 source_id 被列入候选队列而更新 YAML 的 evidence_records 或 review_status。"
        },
        "sources": source_doc.get("sources", []),
        "aliases": aliases,
        "relations": edges,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"OK: {len(aliases)} aliases + {len(edges)} relations -> {OUT.relative_to(ROOT)}")
    print(f"  Candidate-source linked aliases: {report['summary']['aliases_with_candidate_sources']} | verified aliases/relations: 0/{len(aliases)+len(edges)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
