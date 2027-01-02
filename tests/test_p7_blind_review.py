"""P7 tests: blinded pack hygiene, visual task provenance, and reviewer agreement."""
from __future__ import annotations
import json
import sys
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from score_p7_reviews import cohen_kappa, score  # noqa: E402


class P7ReviewPackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base = ROOT / "eval" / "p7"
        cls.a = json.loads((base / "retrieval_blind" / "annotator_A.json").read_text(encoding="utf-8"))
        cls.b = json.loads((base / "retrieval_blind" / "annotator_B.json").read_text(encoding="utf-8"))
        cls.key = json.loads((base / "private" / "answer_key.json").read_text(encoding="utf-8"))
        cls.visual = json.loads((ROOT / "research" / "visual_review_tasks.json").read_text(encoding="utf-8"))
        cls.va = json.loads((base / "visual_blind" / "annotator_A.json").read_text(encoding="utf-8"))
        cls.vb = json.loads((base / "visual_blind" / "annotator_B.json").read_text(encoding="utf-8"))

    def test_retrieval_packs_are_stratified_and_hide_answer_fields(self):
        self.assertEqual(len(self.a["cases"]), 25)
        self.assertEqual(len(self.b["cases"]), 25)
        self.assertEqual(sum(1 for c in self.key["cases"].values() if c["expected_empty"]), 4)
        for pack in (self.a, self.b):
            for case in pack["cases"]:
                self.assertNotIn("relevant_ids", case)
                self.assertNotIn("expected_empty", case)
                self.assertNotIn("source_case_id", case)
                for option in case["candidates"]:
                    self.assertNotIn("entry_id", option)
                    self.assertNotIn("rank", option)

    def test_retrieval_packs_share_tasks_but_randomize_candidate_order(self):
        map_a = {c["query_id"]: [x["option_id"] for x in c["candidates"]] for c in self.a["cases"]}
        map_b = {c["query_id"]: [x["option_id"] for x in c["candidates"]] for c in self.b["cases"]}
        self.assertEqual(set(map_a), set(map_b))
        self.assertTrue(any(map_a[k] != map_b[k] for k in map_a))
        self.assertTrue(all(len(v) == 8 for v in map_a.values()))
        for case_id in map_a:
            self.assertEqual(set(map_a[case_id]), set(map_b[case_id]))

    def test_answer_key_is_separated_from_reviewer_packs(self):
        self.assertEqual(len(self.key["cases"]), 25)
        public = json.dumps([self.a, self.b], ensure_ascii=False)
        self.assertNotIn("reference_relevant_ids", public)
        self.assertNotIn("option_to_entry_id", public)

    def test_reviewer_exports_are_separate_and_do_not_contain_the_answer_key(self):
        for annotator in ("A", "B"):
            archive_path = ROOT / "dist" / f"p7_retrieval_annotator_{annotator}.zip"
            with zipfile.ZipFile(archive_path) as archive:
                names = set(archive.namelist())
                self.assertIn("annotation_pack.json", names)
                self.assertIn("review_protocol.md", names)
                self.assertFalse(any("answer_key" in name for name in names))
                pack = json.loads(archive.read("annotation_pack.json").decode("utf-8"))
                self.assertEqual(pack["annotator"], annotator)
                other = "B" if annotator == "A" else "A"
                self.assertNotEqual(pack["annotator"], other)

    def test_visual_queue_distinguishes_available_and_missing_assets(self):
        summary = self.visual["summary"]
        self.assertEqual(summary["entries"], 22)
        self.assertEqual(summary["images_available"], 3)
        self.assertEqual(summary["images_missing"], 19)
        self.assertEqual(len(self.va["tasks"]), 3)
        self.assertEqual(len(self.vb["tasks"]), 3)
        for task in self.visual["tasks"]:
            for claim in task["candidate_claims"]:
                self.assertEqual(claim["claim_origin"], "existing_frontmatter_candidate_not_visual_truth")
        for pack in (self.va, self.vb):
            self.assertIn("not_assessable", pack["verdict_scale"])


class P7AgreementScoringTests(unittest.TestCase):
    def test_retrieval_scoring_reports_conflicts_without_resolving_them(self):
        a = {"pack_id": "P7-R", "annotator": "A", "cases": [{"query_id": "Q1", "candidates": [
            {"option_id": "O1", "annotation": {"relevance": 3}},
            {"option_id": "O2", "annotation": {"relevance": 0}},
        ]}]}
        b = {"pack_id": "P7-R", "annotator": "B", "cases": [{"query_id": "Q1", "candidates": [
            {"option_id": "O2", "annotation": {"relevance": 0}},
            {"option_id": "O1", "annotation": {"relevance": 2}},
        ]}]}
        report = score("retrieval", a, b)
        self.assertEqual(report["summary"]["paired_candidate_count"], 2)
        self.assertEqual(len(report["conflicts"]), 1)
        self.assertEqual(sum(x["status"] == "needs_adjudication" for x in report["consensus"]), 1)
        self.assertEqual(report["summary"]["cohen_kappa_binary_relevant_threshold_2"], 1.0)
        self.assertGreaterEqual(report["summary"]["quadratic_weighted_cohen_kappa_ordinal"], 0.0)
        self.assertLess(report["summary"]["quadratic_weighted_cohen_kappa_ordinal"], 1.0)

    def test_visual_scoring_does_not_treat_missing_as_negative(self):
        a = {"pack_id": "P7-V", "annotator": "A", "tasks": [{"task_id": "VIS-ANI-01", "candidate_claims": [
            {"claim_id": "C1", "annotation": {"verdict": "visible"}},
            {"claim_id": "C2", "annotation": {"verdict": None}},
        ]}]}
        b = {"pack_id": "P7-V", "annotator": "B", "tasks": [{"task_id": "VIS-ANI-01", "candidate_claims": [
            {"claim_id": "C2", "annotation": {"verdict": "not_visible"}},
            {"claim_id": "C1", "annotation": {"verdict": "visible"}},
        ]}]}
        report = score("visual", a, b)
        self.assertEqual(report["summary"]["paired_claim_count"], 1)
        self.assertEqual(report["summary"]["annotator_A_unrated"], 1)
        self.assertEqual(report["summary"]["annotator_B_unrated"], 0)
        self.assertEqual(report["summary"]["cohen_kappa_nominal"], 1.0)

    def test_quadratic_weighted_kappa_is_one_for_identical_ordinal_ratings(self):
        categories = [0, 1, 2, 3]
        disagreement = [[((i - j) ** 2) / 9.0 for j in categories] for i in categories]
        self.assertEqual(cohen_kappa([0, 2, 3], [0, 2, 3], categories, disagreement), 1.0)

    def test_mismatched_annotators_are_rejected(self):
        a = {"pack_id": "P7", "annotator": "A", "cases": []}
        with self.assertRaises(ValueError):
            score("retrieval", a, a)


if __name__ == "__main__":
    unittest.main()
