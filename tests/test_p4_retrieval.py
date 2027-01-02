"""P4 faceted retrieval, graph paths, alias audit and pluggable vector adapter tests."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))
from semantic_registry import (  # noqa: E402
    diagnose_query_aliases,
    find_relation_path,
    resolve_node_reference,
    semantic_search,
)
from retrieval_backends import hybrid_search  # noqa: E402


class FakeVectorBackend:
    name = "fake-test-backend"

    def search(self, query, entries, limit):
        return [
            {"id": "SWM-04", "score": 0.95},
            {"id": "ANI-03", "score": 0.65},
            {"id": "DOES-NOT-EXIST", "score": 1.0},
            {"id": "SWM-01", "score": "not-a-number"},
        ]


class BrokenVectorBackend:
    name = "broken-test-backend"

    def search(self, query, entries, limit):
        raise RuntimeError("provider unavailable")


class P4RetrievalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = json.loads((ROOT / "dist" / "atlas_ai.json").read_text(encoding="utf-8"))
        cls.registry = cls.payload["semantic_registry"]

    def test_multi_facet_and_category_filters_intersect_semantic_results(self):
        results = semantic_search(
            "奶牛纹比基尼",
            self.payload,
            filters={
                "garment_forms": ["form.bikini"],
                "style_themes": ["theme.cow_print"],
                "wearing_contexts": ["context.swimwear"],
            },
            filter_mode="AND",
        )
        self.assertEqual([row["id"] for row in results], ["ANI-03"])

    def test_or_filter_mode_accepts_any_selected_filter_value(self):
        results = semantic_search(
            "比基尼",
            self.payload,
            filters={"garment_forms": ["form.bikini", "form.qipao"]},
            filter_mode="OR",
        )
        self.assertTrue(results)
        self.assertTrue(all(row["id"] for row in results))

    def test_alias_collisions_are_visible_and_not_silently_resolved(self):
        self.assertEqual(len(self.registry["alias_collisions"]), 12)
        diagnostics = diagnose_query_aliases("latex", self.registry)
        self.assertEqual(len(diagnostics), 1)
        candidates = {row["id"] for row in diagnostics[0]["candidates"]}
        self.assertEqual(candidates, {"mat.latex", "theme.latex"})

    def test_shortest_relation_path_resolves_aliases_and_explains_pending_evidence(self):
        starts = resolve_node_reference("比基尼", self.registry)
        ends = resolve_node_reference("泳装", self.registry)
        self.assertEqual(starts, ["form.bikini"])
        self.assertEqual(ends, ["context.swimwear"])
        path = find_relation_path(self.registry, starts[0], ends[0], max_depth=1)
        self.assertIsNotNone(path)
        self.assertEqual(path["depth"], 1)
        self.assertEqual(path["edges"][0]["type"], "commonly_combined_with")
        self.assertEqual(path["edges"][0]["review_status"], "needs_review")
        self.assertEqual(path["edges"][0]["evidence_basis"], "editorial_hypothesis")

    def test_relation_path_respects_max_depth(self):
        path = find_relation_path(self.registry, "form.bikini", "context.swimwear", max_depth=1)
        self.assertIsNotNone(path)
        with self.assertRaises(ValueError):
            find_relation_path(self.registry, "form.bikini", "context.swimwear", max_depth=0)

    def test_deterministic_vector_adapter_fallback_needs_no_provider(self):
        output = hybrid_search("奶牛纹比基尼", self.payload, limit=3)
        self.assertEqual(output["mode"], "deterministic_fallback")
        self.assertIsNone(output["backend"])
        self.assertEqual(output["results"][0]["id"], "ANI-03")

    def test_vector_backend_failure_falls_back_to_deterministic_retrieval(self):
        output = hybrid_search("奶牛纹比基尼", self.payload, vector_backend=BrokenVectorBackend(), limit=3)
        self.assertEqual(output["mode"], "deterministic_fallback")
        self.assertEqual(output["fallback_reason"], "vector_backend_error")
        self.assertEqual(output["results"][0]["id"], "ANI-03")

    def test_injected_vector_backend_blends_scores_and_ignores_invalid_rows(self):
        output = hybrid_search("竞泳", self.payload, vector_backend=FakeVectorBackend(), limit=5)
        self.assertEqual(output["mode"], "hybrid")
        self.assertEqual(output["backend"], "fake-test-backend")
        ids = {row["id"] for row in output["results"]}
        self.assertNotIn("DOES-NOT-EXIST", ids)
        self.assertIn("SWM-04", ids)
        row = next(row for row in output["results"] if row["id"] == "SWM-04")
        self.assertIn("score_components", row)

    def test_vector_only_results_still_obey_faceted_filters(self):
        # category is a first-class parameter; unknown field values never leak into results.
        output = hybrid_search(
            "无直接词典命中",
            self.payload,
            vector_backend=FakeVectorBackend(),
            category="SWM",
            limit=10,
        )
        self.assertTrue(all(row["category"] == "SWM" for row in output["results"]))

    def test_cli_combined_filters_returns_explainable_results(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPTS / "query_atlas.py"), "奶牛纹比基尼",
             "--form", "form.bikini", "--theme", "theme.cow_print",
             "--context", "context.swimwear", "--mode", "AND"],
            cwd=ROOT, text=True, capture_output=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        output = json.loads(result.stdout)
        self.assertEqual([row["id"] for row in output["results"]], ["ANI-03"])
        self.assertEqual(output["schema_version"], "3.5.0")

    def test_cli_relation_path_returns_structured_explanation(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPTS / "query_atlas.py"),
             "--path-from", "比基尼", "--path-to", "泳装", "--max-depth", "1"],
            cwd=ROOT, text=True, capture_output=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        output = json.loads(result.stdout)
        self.assertEqual(len(output["paths"]), 1)
        self.assertEqual(output["paths"][0]["depth"], 1)

    def test_relation_evidence_metadata_is_mandatory_and_explicitly_unreviewed(self):
        doc = yaml.safe_load((ROOT / "schemas" / "relations.yaml").read_text(encoding="utf-8"))
        self.assertEqual(len(doc["relations"]), 16)
        self.assertTrue(all(edge["evidence_basis"] == "editorial_hypothesis" for edge in doc["relations"]))
        self.assertTrue(all(edge["review_status"] == "needs_review" for edge in doc["relations"]))


if __name__ == "__main__":
    unittest.main()
