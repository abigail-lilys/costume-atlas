"""P2 canonical structure-tag migration and compatibility tests."""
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
from build_index import build_search_blob  # noqa: E402

STRUCTURE_FIELDS = ("tags_silhouette", "tags_opening", "tags_closure", "tags_connection")
EXPECTED_VERSION = "3.1.0"


def read_entry(path):
    text = path.read_text(encoding="utf-8")
    match = re.match(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|$)", text, re.S)
    if not match:
        raise AssertionError(f"Missing YAML frontmatter: {path}")
    return yaml.safe_load(match.group(1))


class StructureTagRegistryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = yaml.safe_load((ROOT / "schemas" / "tags.yaml").read_text(encoding="utf-8"))
        cls.migrations = cls.registry["legacy_cut_migrations"]
        cls.structures = cls.registry["structure_dimensions"]
        cls.field_to_registered = {
            config["field"]: {item["id"] for item in config["items"]}
            for config in cls.structures.values()
        }

    def test_all_legacy_cut_tags_have_exactly_one_registered_migration(self):
        legacy = {item["id"] for item in self.registry["dimensions"]["cut"]["items"]}
        self.assertEqual(set(self.migrations), legacy)
        for legacy_id, target in self.migrations.items():
            self.assertIn(target["field"], STRUCTURE_FIELDS)
            self.assertIn(target["id"], self.field_to_registered[target["field"]], legacy_id)

    def test_each_entry_projects_all_legacy_tags_into_canonical_fields(self):
        paths = sorted((ROOT / "data").rglob("*.md"))
        self.assertEqual(len(paths), 22)
        for path in paths:
            entry = read_entry(path)
            expected = {field: set() for field in STRUCTURE_FIELDS}
            for legacy_id in entry.get("tags_cut", []):
                target = self.migrations[legacy_id]
                expected[target["field"]].add(target["id"])
            for field in STRUCTURE_FIELDS:
                actual = set(entry[field])
                self.assertTrue(expected[field].issubset(actual), f"{entry['id']} missing {field}: {expected[field] - actual}")
                self.assertTrue(actual.issubset(self.field_to_registered[field]), f"{entry['id']} has unregistered {field}")

    def test_search_blob_contains_old_and_new_structural_ids(self):
        payload = json.loads((ROOT / "dist" / "atlas_ai.json").read_text(encoding="utf-8"))
        self.assertEqual(payload["schema_version"], EXPECTED_VERSION)
        self.assertEqual(payload["registry_versions"]["structure_tags"], "1.0.0")
        self.assertEqual(payload["registry_versions"]["tag_migrations"], "1.0.0")
        indexed = {entry["id"]: entry for entry in payload["entries"]}
        for path in sorted((ROOT / "data").rglob("*.md")):
            source = read_entry(path)
            blob = indexed[source["id"]]["search_blob"]
            for field in ("tags_cut", *STRUCTURE_FIELDS):
                for tag in source.get(field, []):
                    self.assertIn(tag.lower(), blob, f"{source['id']} missing {tag}")

    def test_build_search_blob_includes_canonical_structure_fields(self):
        entry = {field: [f"{prefix}.test_value"] for field, prefix in zip(
            STRUCTURE_FIELDS, ("sil", "opening", "closure", "connection")
        )}
        blob = build_search_blob(entry)
        for prefix in ("sil", "opening", "closure", "connection"):
            self.assertIn(f"{prefix}.test_value", blob)

    def test_schema_rejects_wrong_structure_namespace(self):
        import jsonschema
        schema = json.loads((ROOT / "schemas" / "entry.schema.json").read_text(encoding="utf-8"))
        entry = read_entry(next((ROOT / "data").rglob("*.md")))
        entry["tags_silhouette"] = ["opening.backless"]
        errors = list(jsonschema.Draft202012Validator(schema).iter_errors(entry))
        self.assertTrue(errors)


class StructureTagBuildGateTests(unittest.TestCase):
    def test_missing_legacy_projection_aborts_without_overwriting_indexes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "costume-atlas"
            root.mkdir()
            for directory in ("data", "schemas", "scripts"):
                shutil.copytree(ROOT / directory, root / directory)
            (root / "web").mkdir()
            (root / "dist").mkdir()
            sentinel_web = "KEEP-WEB-INDEX-UNCHANGED"
            sentinel_ai = "KEEP-AI-INDEX-UNCHANGED"
            (root / "web" / "data.js").write_text(sentinel_web, encoding="utf-8")
            (root / "dist" / "atlas_ai.json").write_text(sentinel_ai, encoding="utf-8")

            entry_file = root / "data" / "01-animal" / "ANI-01-classic-bunny.md"
            text = entry_file.read_text(encoding="utf-8")
            text = text.replace("tags_opening: [opening.backless]", "tags_opening: []", 1)
            entry_file.write_text(text, encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(root / "scripts" / "build_index.py")],
                cwd=root, text=True, capture_output=True, check=False,
            )
            self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("旧标签尚未迁移", result.stdout)
            self.assertIn("已中止索引构建", result.stdout)
            self.assertEqual((root / "web" / "data.js").read_text(encoding="utf-8"), sentinel_web)
            self.assertEqual((root / "dist" / "atlas_ai.json").read_text(encoding="utf-8"), sentinel_ai)

    def test_migration_script_is_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "costume-atlas"
            root.mkdir()
            shutil.copytree(ROOT / "data", root / "data")
            shutil.copytree(ROOT / "schemas", root / "schemas")
            (root / "scripts").mkdir()
            shutil.copy2(SCRIPTS / "migrate_structure_tags.py", root / "scripts" / "migrate_structure_tags.py")
            source_paths = sorted((root / "data").rglob("*.md"))
            before = {p.relative_to(root).as_posix(): p.read_bytes() for p in source_paths}
            before_bodies = {}
            for path in source_paths:
                raw = before[path.relative_to(root).as_posix()].decode("utf-8")
                match = re.match(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|$)", raw, re.S)
                self.assertIsNotNone(match, path)
                before_bodies[path.relative_to(root).as_posix()] = raw[match.end():]
            command = [sys.executable, str(root / "scripts" / "migrate_structure_tags.py")]
            first = subprocess.run(command, cwd=root, text=True, capture_output=True, check=False)
            self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
            after_first = {p.relative_to(root).as_posix(): p.read_bytes() for p in source_paths}
            for path in source_paths:
                rel = path.relative_to(root).as_posix()
                raw = after_first[rel].decode("utf-8")
                match = re.match(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|$)", raw, re.S)
                self.assertIsNotNone(match, rel)
                self.assertEqual(raw[match.end():], before_bodies[rel], f"Markdown body changed: {rel}")
                self.assertIsInstance(yaml.safe_load(match.group(1)), dict)
            second = subprocess.run(command, cwd=root, text=True, capture_output=True, check=False)
            self.assertEqual(second.returncode, 0, second.stdout + second.stderr)
            after_second = {p.relative_to(root).as_posix(): p.read_bytes() for p in source_paths}
            self.assertEqual(after_first, after_second)
            self.assertEqual(set(before), set(after_second))


if __name__ == "__main__":
    unittest.main()
