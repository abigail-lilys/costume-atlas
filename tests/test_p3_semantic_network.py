"""P3 alias governance, lifecycle, relation graph and explainable retrieval tests."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))
from semantic_registry import normalize_term, resolve_query_nodes, semantic_search  # noqa: E402


def read_frontmatter(path):
    raw = path.read_text(encoding="utf-8")
    match = re.match(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|$)", raw, re.S)
    if not match:
        raise AssertionError(f"Missing frontmatter: {path}")
    return yaml.safe_load(match.group(1)), raw, match


def copy_project(destination: Path):
    destination.mkdir(parents=True)
    for directory in ("data", "schemas", "scripts"):
        shutil.copytree(ROOT / directory, destination / directory)
    (destination / "web").mkdir()
    (destination / "dist").mkdir()


class P3RegistryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = json.loads((ROOT / "dist" / "atlas_ai.json").read_text(encoding="utf-8"))
        cls.registry = cls.payload["semantic_registry"]
        cls.tags = yaml.safe_load((ROOT / "schemas" / "tags.yaml").read_text(encoding="utf-8"))
        cls.relations = yaml.safe_load((ROOT / "schemas" / "relations.yaml").read_text(encoding="utf-8"))

    def test_index_exports_semantic_registry_versions_and_node_inventory(self):
        self.assertEqual(self.payload["schema_version"], "3.4.0")
        self.assertEqual(self.payload["registry_versions"]["semantic_governance"], "1.1.0")
        self.assertEqual(self.payload["registry_versions"]["relations"], "1.2.0")
        self.assertEqual(len(self.registry["nodes"]), 93)
        self.assertGreater(len(self.registry["alias_index"]), 250)
        self.assertEqual(len(self.registry["relations"]), 16)
        self.assertEqual(self.payload["total_entries"], 22)

    def test_aliases_normalize_and_resolve_to_registered_nodes(self):
        self.assertEqual(normalize_term("  HIGH_LEG CUT  "), "high leg cut")
        direct, expanded, terms = resolve_query_nodes("奶牛纹比基尼", self.registry)
        self.assertIn("theme.cow_print", direct)
        self.assertIn("form.bikini", direct)
        self.assertIn("theme.animal_motif", expanded)
        self.assertIn("context.swimwear", expanded)
        self.assertIn("奶牛纹", terms)

    def test_legacy_aliases_expand_to_canonical_structure_tags(self):
        direct, expanded, _ = resolve_query_nodes("前拉链", self.registry)
        self.assertIn("cut.front_zip", direct)
        self.assertIn("closure.front_zip", direct + expanded)

    def test_relation_aware_retrieval_ranks_exact_concept_match_first(self):
        results = semantic_search("奶牛纹比基尼", self.payload, limit=5)
        self.assertGreaterEqual(len(results), 1)
        self.assertEqual(results[0]["id"], "ANI-03")
        self.assertIn("theme.cow_print", results[0]["direct_matches"])
        self.assertIn("context.swimwear", results[0]["related_matches"])
        self.assertTrue(results[0]["expansion_evidence"])
        # Explanations must only include edges whose expanded target is present on that entry.
        by_id = {entry["id"]: entry for entry in self.payload["entries"]}
        for result in results:
            own = set(by_id[result["id"]].get("semantic_node_ids", []))
            for evidence in result["expansion_evidence"]:
                if evidence["type"] == "legacy_migration":
                    self.assertIn(evidence["target"], own)
                else:
                    self.assertTrue(evidence["source"] in own or evidence["target"] in own)

    def test_disabling_relation_expansion_removes_related_only_hits(self):
        with_relations = semantic_search("奶牛纹", self.payload, limit=10, expand_relations=True)
        without_relations = semantic_search("奶牛纹", self.payload, limit=10, expand_relations=False)
        self.assertGreaterEqual(len(with_relations), len(without_relations))
        self.assertTrue(all(not row["related_matches"] for row in without_relations))


class P3LifecycleAndBuildGateTests(unittest.TestCase):
    def test_deprecated_entry_tag_warns_but_remains_compatible(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "costume-atlas"
            copy_project(root)
            tags_path = root / "schemas" / "tags.yaml"
            tags = yaml.safe_load(tags_path.read_text(encoding="utf-8"))
            tags["governance"]["lifecycle"]["overrides"]["cut.front_zip"] = {
                "status": "deprecated",
                "replacement": "closure.front_zip",
                "reason": "测试生命周期迁移警告",
            }
            tags_path.write_text(yaml.safe_dump(tags, allow_unicode=True, sort_keys=False), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(root / "scripts" / "validate.py")],
                cwd=root, text=True, capture_output=True, check=False,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("deprecated 标签", result.stdout)

    def test_retired_entry_tag_blocks_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "costume-atlas"
            copy_project(root)
            tags_path = root / "schemas" / "tags.yaml"
            tags = yaml.safe_load(tags_path.read_text(encoding="utf-8"))
            tags["governance"]["lifecycle"]["overrides"]["cut.front_zip"] = {
                "status": "retired",
                "replacement": "closure.front_zip",
                "reason": "测试退役规则",
            }
            tags_path.write_text(yaml.safe_dump(tags, allow_unicode=True, sort_keys=False), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(root / "scripts" / "validate.py")],
                cwd=root, text=True, capture_output=True, check=False,
            )
            self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("使用了 retired 标签", result.stdout)

    def test_conflict_relation_warns_without_rejecting_mixed_design(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "costume-atlas"
            copy_project(root)
            entry_path = root / "data" / "06-bondage" / "BND-02-latex-catsuit.md"
            raw = entry_path.read_text(encoding="utf-8")
            raw = raw.replace("tags_material: [mat.latex]", "tags_material: [mat.latex, mat.ribbed_knit]", 1)
            entry_path.write_text(raw, encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(root / "scripts" / "validate.py")],
                cwd=root, text=True, capture_output=True, check=False,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("冲突提示标签 mat.latex + mat.ribbed_knit", result.stdout)

    def test_narrower_than_cycle_blocks_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "costume-atlas"
            copy_project(root)
            relation_path = root / "schemas" / "relations.yaml"
            relations = yaml.safe_load(relation_path.read_text(encoding="utf-8"))
            relations["relations"].append({
                "source": "theme.animal_motif",
                "type": "narrower_than",
                "target": "theme.cow_print",
                "rationale": "故意构造的循环测试边",
            })
            relation_path.write_text(yaml.safe_dump(relations, allow_unicode=True, sort_keys=False), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(root / "scripts" / "validate.py")],
                cwd=root, text=True, capture_output=True, check=False,
            )
            self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("narrower_than 关系存在循环", result.stdout)

    def test_unknown_relation_endpoint_aborts_index_without_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "costume-atlas"
            copy_project(root)
            relation_path = root / "schemas" / "relations.yaml"
            relations = yaml.safe_load(relation_path.read_text(encoding="utf-8"))
            relations["relations"][0]["target"] = "theme.not_registered"
            relation_path.write_text(yaml.safe_dump(relations, allow_unicode=True, sort_keys=False), encoding="utf-8")
            sentinel_web, sentinel_ai = "KEEP-WEB", "KEEP-AI"
            (root / "web" / "data.js").write_text(sentinel_web, encoding="utf-8")
            (root / "dist" / "atlas_ai.json").write_text(sentinel_ai, encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(root / "scripts" / "build_index.py")],
                cwd=root, text=True, capture_output=True, check=False,
            )
            self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("关系 target 未注册", result.stdout)
            self.assertEqual((root / "web" / "data.js").read_text(encoding="utf-8"), sentinel_web)
            self.assertEqual((root / "dist" / "atlas_ai.json").read_text(encoding="utf-8"), sentinel_ai)

    def test_query_cli_returns_explainable_results(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPTS / "query_atlas.py"), "奶牛纹比基尼", "--limit", "3"],
            cwd=ROOT, text=True, capture_output=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        output = json.loads(result.stdout)
        self.assertEqual(output["results"][0]["id"], "ANI-03")
        self.assertIn("expansion_evidence", output["results"][0])


if __name__ == "__main__":
    unittest.main()
