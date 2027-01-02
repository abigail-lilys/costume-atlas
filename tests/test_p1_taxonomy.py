"""P1 tests for Draft 2020-12 validation and orthogonal classification facets."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = PROJECT_ROOT / "schemas" / "entry.schema.json"
FACETS_PATH = PROJECT_ROOT / "schemas" / "facets.yaml"
TAGS_PATH = PROJECT_ROOT / "schemas" / "tags.yaml"

BASELINE_IDS = {
    "ANI-01", "ANI-02", "ANI-03",
    "UNI-01", "UNI-02", "UNI-03", "UNI-04", "UNI-05", "UNI-06",
    "SWM-01", "SWM-02", "SWM-03", "SWM-04",
    "LIN-01", "LIN-02", "LIN-03",
    "FAN-01", "FAN-02",
    "BND-01", "BND-02",
    "TRD-01", "TRD-02",
}
FACET_FIELDS = ("garment_forms", "style_themes", "wearing_contexts")


def load_frontmatter(path):
    text = path.read_text(encoding="utf-8")
    match = re.match(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|$)", text, re.S)
    if not match:
        raise AssertionError(f"Missing YAML frontmatter: {path}")
    return yaml.safe_load(match.group(1))


class Draft202012SchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(cls.schema)
        cls.validator = Draft202012Validator(cls.schema)

    def test_all_entries_pass_the_real_draft_2020_12_engine(self):
        entry_files = sorted((PROJECT_ROOT / "data").rglob("*.md"))
        self.assertEqual(len(entry_files), 22)
        for path in entry_files:
            entry = load_frontmatter(path)
            errors = list(self.validator.iter_errors(entry))
            self.assertEqual(errors, [], f"{path}: {errors}")

    def test_schema_rejects_invalid_types_and_missing_facets(self):
        path = next((PROJECT_ROOT / "data").rglob("*.md"))
        entry = load_frontmatter(path)

        invalid_type = dict(entry)
        invalid_type["exposure_level"] = "3"
        self.assertTrue(list(self.validator.iter_errors(invalid_type)))

        missing_facet = dict(entry)
        del missing_facet["garment_forms"]
        self.assertTrue(list(self.validator.iter_errors(missing_facet)))

        unknown_property = dict(entry)
        unknown_property["garment_form"] = ["form.bodysuit"]
        self.assertTrue(list(self.validator.iter_errors(unknown_property)))


class FacetMigrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.facets = yaml.safe_load(FACETS_PATH.read_text(encoding="utf-8"))["dimensions"]
        cls.registered = {
            field: {item["id"] for item in config["items"]}
            for field, config in cls.facets.items()
        }
        cls.entries = [
            (path, load_frontmatter(path))
            for path in sorted((PROJECT_ROOT / "data").rglob("*.md"))
        ]

    def test_all_legacy_ids_are_preserved_and_facets_are_registered(self):
        actual_ids = {entry["id"] for _, entry in self.entries}
        self.assertEqual(actual_ids, BASELINE_IDS)

        for path, entry in self.entries:
            for field in FACET_FIELDS:
                self.assertTrue(entry.get(field), f"{path}: {field} is empty")
                for value in entry[field]:
                    self.assertIn(value, self.registered[field], f"{path}: unregistered {value}")

    def test_old_category_and_id_prefix_are_retained(self):
        for path, entry in self.entries:
            self.assertTrue(entry["id"].startswith(entry["category"] + "-"), path)

    def test_index_search_blob_contains_all_three_facet_dimensions(self):
        payload = json.loads((PROJECT_ROOT / "dist" / "atlas_ai.json").read_text(encoding="utf-8"))
        self.assertEqual(payload["schema_version"], "3.4.0")
        self.assertEqual(payload["registry_versions"]["entry_schema"], "3.1.0")
        self.assertEqual(payload["registry_versions"]["facets"], "1.0.0")
        self.assertEqual(payload["total_entries"], 22)
        by_id = {entry["id"]: entry for entry in payload["entries"]}
        for _, source in self.entries:
            indexed = by_id[source["id"]]
            blob = indexed["search_blob"]
            for field in FACET_FIELDS:
                for value in source[field]:
                    self.assertIn(value.lower(), blob, f"{source['id']}: {value}")

    def test_registry_has_non_empty_definitions_for_every_dimension(self):
        for field in FACET_FIELDS:
            self.assertGreater(len(self.registered[field]), 0)
            self.assertTrue(all(value.startswith({
                "garment_forms": "form.",
                "style_themes": "theme.",
                "wearing_contexts": "context.",
            }[field]) for value in self.registered[field]))

    def test_unregistered_facet_value_is_rejected_by_the_build_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "costume-atlas"
            root.mkdir()
            shutil.copytree(PROJECT_ROOT / "data", root / "data")
            shutil.copytree(PROJECT_ROOT / "schemas", root / "schemas")
            shutil.copytree(PROJECT_ROOT / "scripts", root / "scripts")
            (root / "web").mkdir()
            (root / "dist").mkdir()
            sentinel_web = "KEEP-WEB-INDEX-UNCHANGED"
            sentinel_ai = "KEEP-AI-INDEX-UNCHANGED"
            (root / "web" / "data.js").write_text(sentinel_web, encoding="utf-8")
            (root / "dist" / "atlas_ai.json").write_text(sentinel_ai, encoding="utf-8")

            entry_file = next(
                path for path in (root / "data").rglob("*.md")
                if "form.bodysuit" in path.read_text(encoding="utf-8")
            )
            content = entry_file.read_text(encoding="utf-8")
            content = content.replace("form.bodysuit", "form.not_registered", 1)
            entry_file.write_text(content, encoding="utf-8")

            result = subprocess.run(
                [sys.executable, str(root / "scripts" / "build_index.py")],
                cwd=root,
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("未注册分类维度值", result.stdout)
            self.assertIn("已中止索引构建", result.stdout)
            self.assertEqual((root / "web" / "data.js").read_text(encoding="utf-8"), sentinel_web)
            self.assertEqual((root / "dist" / "atlas_ai.json").read_text(encoding="utf-8"), sentinel_ai)


if __name__ == "__main__":
    unittest.main()
