"""P5 tests for provenance gates, alias governance and retrieval evaluation."""
from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))
from evaluate_retrieval import evaluate  # noqa: E402
from semantic_registry import build_semantic_registry, diagnose_query_aliases  # noqa: E402
from validate import validate_evidence_records, validate_evidence_basis_match, validate_review_gate  # noqa: E402


class P5AliasGovernanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tags = yaml.safe_load((ROOT / "schemas" / "tags.yaml").read_text(encoding="utf-8"))
        cls.facets = yaml.safe_load((ROOT / "schemas" / "facets.yaml").read_text(encoding="utf-8"))
        cls.relations = yaml.safe_load((ROOT / "schemas" / "relations.yaml").read_text(encoding="utf-8"))
        cls.registry = json.loads((ROOT / "dist" / "atlas_ai.json").read_text(encoding="utf-8"))["semantic_registry"]

    def test_all_explicit_aliases_have_lifecycle_and_evidence_status(self):
        aliases = self.tags["governance"]["aliases"]
        self.assertEqual(len(aliases), 42)
        for alias in aliases:
            self.assertIn(alias["status"], {"active", "deprecated", "retired"})
            self.assertIn(alias["review_status"], {"needs_review", "verified", "rejected"})
            self.assertIn(alias["evidence_basis"], {
                "editorial_hypothesis", "curatorial_definition", "corpus_observation", "external_source"
            })
            self.assertIsInstance(alias["evidence_records"], list)
        self.assertEqual(self.registry["alias_review_summary"]["needs_review"], 42)
        self.assertEqual(self.registry["alias_review_summary"]["verified"], 0)

    def test_ambiguous_alias_diagnostic_exposes_candidate_evidence_status(self):
        result = diagnose_query_aliases("latex", self.registry)
        self.assertEqual(len(result), 1)
        ids = {candidate["id"] for candidate in result[0]["candidates"]}
        self.assertEqual(ids, {"mat.latex", "theme.latex"})
        for candidate in result[0]["candidates"]:
            self.assertIn("alias_review_statuses", candidate)
            self.assertIn("evidence_bases", candidate)

    def test_retired_alias_is_retained_for_audit_but_removed_from_live_resolution(self):
        tags = copy.deepcopy(self.tags)
        facets = {"dimensions": {}}
        relations = {"version": "test", "relation_types": {}, "relations": []}
        tags["dimensions"] = {"test": {"items": [{"id": "test.one", "zh": "规范名称", "en": "Canonical", "ja": "正規名称"}]}}
        tags["structure_dimensions"] = {}
        tags["governance"] = {
            "version": "test",
            "lifecycle": {"default_status": "active", "overrides": {}},
            "aliases": [{
                "term": "旧称", "locale": "zh-Hans", "target": "test.one",
                "status": "retired", "review_status": "needs_review",
                "evidence_basis": "editorial_hypothesis", "evidence_records": [],
                "evidence_gap": "旧称已停用，仅保留审计记录。",
            }],
        }
        registry = build_semantic_registry(tags, facets, relations)
        self.assertNotIn("旧称", registry["alias_index"])
        self.assertEqual(registry["alias_record_index"]["旧称"][0]["status"], "retired")


class P5EvidenceGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tags = yaml.safe_load((ROOT / "schemas" / "tags.yaml").read_text(encoding="utf-8"))
        cls.relations = yaml.safe_load((ROOT / "schemas" / "relations.yaml").read_text(encoding="utf-8"))

    def test_existing_relations_are_explicitly_unverified_without_fabricated_sources(self):
        self.assertEqual(len(self.relations["relations"]), 16)
        for edge in self.relations["relations"]:
            self.assertEqual(edge["review_status"], "needs_review")
            self.assertEqual(edge["evidence_basis"], "editorial_hypothesis")
            self.assertEqual(edge["evidence_records"], [])
            self.assertTrue(edge["evidence_gap"])

    def test_existing_aliases_are_explicitly_pending_review(self):
        aliases = self.tags["governance"]["aliases"]
        self.assertEqual(len(aliases), 42)
        self.assertTrue(all(alias["review_status"] == "needs_review" for alias in aliases))
        self.assertTrue(all(alias["evidence_records"] == [] for alias in aliases))
        self.assertTrue(all(alias["evidence_gap"] for alias in aliases))

    def test_verified_claim_requires_reviewer_date_and_provenance(self):
        errors = []
        validate_review_gate(
            "verified", "editorial_hypothesis", [], None, None,
            "fixture relation", errors,
        )
        self.assertGreaterEqual(len(errors), 3)
        self.assertTrue(any("reviewer" in error for error in errors))
        self.assertTrue(any("evidence_records" in error for error in errors))
        self.assertTrue(any("编辑假设" in error for error in errors))

    def test_external_source_record_requires_a_valid_http_uri(self):
        errors = []
        valid = validate_evidence_records(
            [{"kind": "external_source", "title": "Example", "uri": "not-a-url"}],
            "fixture relation", errors,
        )
        self.assertFalse(valid)
        self.assertTrue(any("有效 http(s) uri" in error for error in errors))

    def test_declared_evidence_basis_must_match_its_provenance_record(self):
        errors = []
        validate_evidence_basis_match(
            "external_source", [{"kind": "internal_entry", "entry_id": "ANI-01"}],
            "fixture relation", errors,
        )
        self.assertTrue(any("缺少匹配的 external_source" in error for error in errors))


class P5RetrievalEvaluationTests(unittest.TestCase):
    def test_curated_regression_set_meets_declared_thresholds(self):
        payload = json.loads((ROOT / "dist" / "atlas_ai.json").read_text(encoding="utf-8"))
        cases = json.loads((ROOT / "eval" / "retrieval_cases.json").read_text(encoding="utf-8"))
        report = evaluate(payload, cases, limit=10)
        metrics = report["metrics"]
        self.assertEqual(metrics["case_count"], 65)
        self.assertEqual(metrics["positive_case_count"], 61)
        self.assertEqual(metrics["negative_no_hit_accuracy"], 1.0)
        self.assertGreaterEqual(metrics["mrr_at_10"], cases["metrics"]["minimum_mrr_at_10"])
        self.assertGreaterEqual(metrics["recall_at_k"]["5"], cases["metrics"]["minimum_recall_at_5"])
        self.assertTrue(all(case["hit_at_1"] for case in report["cases"] if not case["expected_empty"]))
        self.assertTrue(all(not case["ranked_ids"] for case in report["cases"] if case["expected_empty"]))

    def test_evaluation_fixture_declares_its_limited_judgment_scope(self):
        cases = json.loads((ROOT / "eval" / "retrieval_cases.json").read_text(encoding="utf-8"))
        self.assertEqual(cases["judgment_scope"], "internal_entry_metadata_and_synthetic_negative_controls")
        self.assertIn("非独立专家标注", cases["description"])


if __name__ == "__main__":
    unittest.main()
