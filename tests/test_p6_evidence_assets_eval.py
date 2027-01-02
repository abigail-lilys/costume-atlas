"""P6 tests for evidence queue, sourced term candidates, image task queue and eval slices."""
from __future__ import annotations
import json
import sys
import unittest
from pathlib import Path
from urllib.parse import urlparse

import yaml

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))
from evaluate_retrieval import evaluate  # noqa: E402


class P6EvidenceReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tags = yaml.safe_load((ROOT / "schemas" / "tags.yaml").read_text(encoding="utf-8"))
        cls.relations = yaml.safe_load((ROOT / "schemas" / "relations.yaml").read_text(encoding="utf-8"))
        cls.sources = json.loads((ROOT / "research" / "terminology_sources.json").read_text(encoding="utf-8"))
        cls.assessments = json.loads((ROOT / "research" / "terminology_candidate_assessments.json").read_text(encoding="utf-8"))
        cls.queue = json.loads((ROOT / "dist" / "evidence_review_queue.json").read_text(encoding="utf-8"))

    def test_source_registry_has_unique_ids_and_valid_urls(self):
        sources = self.sources["sources"]
        ids = [item["source_id"] for item in sources]
        self.assertEqual(len(ids), len(set(ids)))
        for item in sources:
            parsed = urlparse(item["url"])
            self.assertIn(parsed.scheme, {"http", "https"})
            self.assertTrue(parsed.netloc)
            self.assertTrue(item["limitations"])

    def test_candidate_source_assessments_do_not_upgrade_yaml_evidence(self):
        self.assertEqual(len(self.assessments["assessments"]), 5)
        self.assertTrue(all(a["source_ids"] for a in self.assessments["assessments"]))
        self.assertTrue(all(a["pending_questions"] for a in self.assessments["assessments"]))
        self.assertTrue(all(a["review_status"] != "verified" for a in self.assessments["assessments"] if "review_status" in a))
        self.assertTrue(all(not a["evidence_records"] for a in self.tags["governance"]["aliases"]))
        self.assertTrue(all(not edge["evidence_records"] for edge in self.relations["relations"]))
        self.assertTrue(all(a["review_status"] == "needs_review" for a in self.tags["governance"]["aliases"]))
        self.assertTrue(all(edge["review_status"] == "needs_review" for edge in self.relations["relations"]))

    def test_review_queue_covers_all_aliases_and_relations_without_claiming_verification(self):
        summary = self.queue["summary"]
        self.assertEqual(summary["alias_items"], 42)
        self.assertEqual(summary["relation_items"], 16)
        self.assertEqual(summary["total_review_items"], 58)
        self.assertEqual(summary["aliases_with_candidate_sources"], 11)
        self.assertEqual(summary["relations_with_candidate_sources"], 0)
        self.assertEqual(summary["aliases_verified"], 0)
        self.assertEqual(summary["relations_verified"], 0)
        self.assertEqual(len(self.queue["aliases"]), 42)
        self.assertEqual(len(self.queue["relations"]), 16)


class P6AssetQueueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.queue = json.loads((ROOT / "dist" / "asset_production_queue.json").read_text(encoding="utf-8"))

    def test_asset_queue_lists_only_missing_images_and_preserves_real_completion_count(self):
        self.assertEqual(self.queue["total_entries"], 22)
        self.assertEqual(self.queue["images_available"], 3)
        self.assertEqual(self.queue["images_missing"], 19)
        self.assertEqual(self.queue["coverage_percent"], 13.6)
        self.assertEqual(len(self.queue["tasks"]), 19)
        for task in self.queue["tasks"]:
            self.assertEqual(task["asset_status"], "missing_not_created")
            self.assertEqual(task["rights_status"], "pending_source_and_license_review")
            self.assertGreaterEqual(len(task["brief"]["must_show_features"]), 3)
            self.assertLessEqual(len(task["brief"]["must_show_features"]), 5)
            self.assertGreaterEqual(len(task["brief"]["tag_inventory"]), len(task["brief"]["must_show_features"]))
            self.assertTrue(task["acceptance_checks"])
            # 成年底线仍在；
            constraints = " ".join(task["brief"]["coverage_constraints"])
            self.assertIn("成年", constraints)
            self.assertIn("tension_checklist", task["brief"])
            self.assertGreaterEqual(len(task["brief"]["tension_checklist"]), 3)
            self.assertIsNone(task["provenance"]["creator_or_model"])

    def test_existing_image_assets_are_not_in_the_production_queue(self):
        existing_ids = {"ANI-01", "ANI-03", "UNI-01"}
        queued_ids = {task["entry_id"] for task in self.queue["tasks"]}
        self.assertFalse(existing_ids & queued_ids)

    def test_brief_preserves_entry_anatomy_without_forced_desensitization(self):
        """词条原文里的结构描述不应被脚本强制改成‘不透明内层’式说明书。"""
        for task in self.queue["tasks"]:
            notes = task["brief"].get("anatomy_notes") or ""
            # 允许高暴露结构描述出现在 brief；禁止再出现旧的强制降敏占位句
            self.assertNotIn("不透明贴身内层与装饰细带", notes)
            self.assertNotIn("关键部位由不透明几何贴片与内层服装完整覆盖", notes)


class P6RetrievalEvaluationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = json.loads((ROOT / "dist" / "atlas_ai.json").read_text(encoding="utf-8"))
        cls.cases = json.loads((ROOT / "eval" / "retrieval_cases.json").read_text(encoding="utf-8"))
        cls.report = evaluate(cls.payload, cls.cases, limit=10)

    def test_expanded_eval_set_has_stratified_minimum_sample_size(self):
        metrics = self.report["metrics"]
        self.assertEqual(metrics["case_count"], 65)
        self.assertGreaterEqual(metrics["positive_case_count"], 50)
        self.assertGreaterEqual(metrics["negative_case_count"], 3)
        self.assertIn("ja_canonical_title", self.report["slice_metrics"])
        self.assertIn("zh_entry_alias", self.report["slice_metrics"])
        self.assertIn("negative_unknown", self.report["slice_metrics"])

    def test_slice_metrics_reconcile_with_global_counts(self):
        slices = self.report["slice_metrics"]
        self.assertEqual(sum(item["case_count"] for item in slices.values()), self.report["metrics"]["case_count"])
        self.assertEqual(sum(item["positive_case_count"] for item in slices.values()), self.report["metrics"]["positive_case_count"])
        self.assertEqual(sum(item["negative_case_count"] for item in slices.values()), self.report["metrics"]["negative_case_count"])
        self.assertEqual(slices["negative_unknown"]["negative_no_hit_accuracy"], 1.0)
        self.assertIsNone(slices["negative_unknown"]["top1_accuracy"])

    def test_eval_policy_does_not_claim_expert_or_user_data(self):
        policy = self.cases["annotation_policy"]
        self.assertFalse(policy["expert_independent_annotation"])
        self.assertFalse(policy["user_behavior_data"])
        self.assertIn("非独立专家标注", self.cases["description"])
        self.assertEqual(self.report["metrics"]["negative_no_hit_accuracy"], 1.0)


if __name__ == "__main__":
    unittest.main()
