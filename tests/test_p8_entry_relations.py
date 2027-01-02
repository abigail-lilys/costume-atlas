"""P8 entry-level variant relation tests; intentionally separate from semantic graph tests."""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from entry_relations import build_entry_relation_index, validate_entry_relations  # noqa: E402


VALID = {
    "version": "0.1.0",
    "relation_types": {"variant_of": {"direction": "directed", "query_expansion": "opt_in"}},
    "relations": [{
        "source_entry": "ANI-02",
        "type": "variant_of",
        "target_entry": "ANI-01",
        "rationale": "保留经典识别锚点并反转躯干覆盖拓扑。",
        "retained_anchors": ["兔耳", "领结", "假袖口"],
        "transformations": ["躯干覆盖拓扑反转"],
        "evidence_basis": "editorial_hypothesis",
        "review_status": "needs_review",
        "evidence_records": [],
        "evidence_gap": "只有内部策展分析，尚无独立审校。",
        "reviewed_by": None,
        "reviewed_at": None,
    }],
}


class P8EntryRelationTests(unittest.TestCase):
    IDS = {"ANI-01", "ANI-02"}

    def test_valid_variant_relation_passes_and_builds_bidirectional_display_links(self):
        self.assertEqual(validate_entry_relations(VALID, self.IDS), [])
        entries = [
            {"id": "ANI-01", "name_zh": "经典兔女郎", "name_en": "Classic Bunny Girl"},
            {"id": "ANI-02", "name_zh": "逆兔女郎", "name_en": "Reverse Bunny Suit"},
        ]
        index = build_entry_relation_index(copy.deepcopy(VALID), entries)
        by_id = {entry["id"]: entry for entry in entries}
        self.assertEqual(by_id["ANI-02"]["variant_parent_ids"], ["ANI-01"])
        self.assertEqual(by_id["ANI-01"]["variant_child_ids"], ["ANI-02"])
        self.assertEqual(by_id["ANI-02"]["related_entries"][0]["role"], "prototype")
        self.assertEqual(by_id["ANI-01"]["related_entries"][0]["role"], "variant")
        self.assertEqual(index["summary"]["needs_review"], 1)

    def test_unknown_endpoint_is_rejected(self):
        doc = copy.deepcopy(VALID)
        doc["relations"][0]["target_entry"] = "ANI-99"
        self.assertTrue(any("target_entry 不存在" in error for error in validate_entry_relations(doc, self.IDS)))

    def test_self_loop_is_rejected(self):
        doc = copy.deepcopy(VALID)
        doc["relations"][0]["target_entry"] = "ANI-02"
        self.assertTrue(any("不允许自环" in error for error in validate_entry_relations(doc, self.IDS)))

    def test_reverse_edge_creates_cycle_and_is_rejected(self):
        doc = copy.deepcopy(VALID)
        reverse = copy.deepcopy(doc["relations"][0])
        reverse["source_entry"], reverse["target_entry"] = "ANI-01", "ANI-02"
        doc["relations"].append(reverse)
        self.assertTrue(any("存在循环" in error for error in validate_entry_relations(doc, self.IDS)))

    def test_duplicate_edge_is_rejected(self):
        doc = copy.deepcopy(VALID)
        doc["relations"].append(copy.deepcopy(doc["relations"][0]))
        self.assertTrue(any("重复关系边" in error for error in validate_entry_relations(doc, self.IDS)))

    def test_semantic_hypothesis_cannot_be_verified_without_provenance(self):
        doc = copy.deepcopy(VALID)
        edge = doc["relations"][0]
        edge["review_status"] = "verified"
        edge["reviewed_by"] = "reviewer"
        edge["reviewed_at"] = "2027-01-02"
        self.assertTrue(any("不得标记为 verified" in error for error in validate_entry_relations(doc, self.IDS)))

    def test_entry_graph_is_separate_and_does_not_inject_into_semantic_registry(self):
        semantic_registry = {"nodes": {"form.bodysuit": {}}, "relations": []}
        entries = [{"id": "ANI-01", "name_zh": "经典兔女郎"}, {"id": "ANI-02", "name_zh": "逆兔女郎"}]
        entry_graph = build_entry_relation_index(copy.deepcopy(VALID), entries)
        self.assertEqual(set(semantic_registry["nodes"]), {"form.bodysuit"})
        self.assertEqual(semantic_registry["relations"], [])
        self.assertEqual(len(entry_graph["relations"]), 1)

    def test_malformed_relation_type_config_returns_errors_instead_of_crashing(self):
        doc = copy.deepcopy(VALID)
        doc["relation_types"]["variant_of"] = ["not", "a", "mapping"]
        errors = validate_entry_relations(doc, self.IDS)
        self.assertTrue(any("必须使用字符串 ID 和对象配置" in error for error in errors))

    def test_rejected_relation_remains_auditable_but_is_not_displayed_as_active_link(self):
        doc = copy.deepcopy(VALID)
        doc["relations"][0]["review_status"] = "rejected"
        entries = [{"id": "ANI-01"}, {"id": "ANI-02"}]
        index = build_entry_relation_index(doc, entries)
        by_id = {entry["id"]: entry for entry in entries}
        self.assertEqual(len(index["relations"]), 1)
        self.assertEqual(by_id["ANI-02"]["related_entries"], [])


if __name__ == "__main__":
    unittest.main()
