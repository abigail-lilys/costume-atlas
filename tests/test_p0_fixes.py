"""Regression tests for the Stage03 P0 search/build safeguards.

Run with: python -m unittest discover -s tests -v
"""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = PROJECT_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))
from build_index import build_search_blob  # noqa: E402


class SearchIndexTests(unittest.TestCase):
    def test_all_normalized_tag_namespaces_are_searchable(self):
        entry = {
            "id": "TST-01",
            "name_zh": "测试服装",
            "name_ja": "テスト",
            "name_en": "Test Outfit",
            "tags_cut": ["cut.highleg"],
            "tags_material": ["mat.pvc"],
            "tags_accessory": ["acc.choker"],
            "tags_state": ["st.intact"],
        }
        blob = build_search_blob(entry)
        for tag in ("cut.highleg", "mat.pvc", "acc.choker", "st.intact"):
            with self.subTest(tag=tag):
                self.assertIn(tag, blob)

    def test_all_current_entry_tags_are_in_generated_search_blobs(self):
        generated = json.loads((PROJECT_ROOT / "dist" / "atlas_ai.json").read_text(encoding="utf-8"))
        tag_fields = ("tags_cut", "tags_material", "tags_accessory", "tags_state")
        for entry in generated["entries"]:
            blob = entry.get("search_blob", "")
            for field in tag_fields:
                for tag in entry.get(field, []):
                    with self.subTest(entry=entry.get("id"), tag=tag):
                        self.assertIn(tag.lower(), blob)


class BuildGateTests(unittest.TestCase):
    def test_invalid_entry_aborts_build_without_overwriting_indexes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "costume-atlas"
            root.mkdir()
            shutil.copytree(PROJECT_ROOT / "data", root / "data")
            shutil.copytree(PROJECT_ROOT / "schemas", root / "schemas")
            (root / "scripts").mkdir()
            shutil.copy2(SCRIPTS / "build_index.py", root / "scripts" / "build_index.py")
            shutil.copy2(SCRIPTS / "validate.py", root / "scripts" / "validate.py")
            shutil.copy2(SCRIPTS / "semantic_registry.py", root / "scripts" / "semantic_registry.py")
            shutil.copy2(SCRIPTS / "entry_relations.py", root / "scripts" / "entry_relations.py")
            (root / "web").mkdir()
            (root / "dist").mkdir()
            sentinel_web = "KEEP-WEB-INDEX-UNCHANGED"
            sentinel_ai = "KEEP-AI-INDEX-UNCHANGED"
            (root / "web" / "data.js").write_text(sentinel_web, encoding="utf-8")
            (root / "dist" / "atlas_ai.json").write_text(sentinel_ai, encoding="utf-8")

            entry_file = next((root / "data").rglob("*.md"))
            content = entry_file.read_text(encoding="utf-8")
            lines = content.splitlines()
            for index, line in enumerate(lines):
                if line.startswith("name_zh:"):
                    del lines[index]
                    break
            else:
                self.fail("Test fixture has no name_zh field to corrupt")
            entry_file.write_text("\n".join(lines) + "\n", encoding="utf-8")

            result = subprocess.run(
                [sys.executable, str(root / "scripts" / "build_index.py")],
                cwd=root,
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("FAILED", result.stdout)
            self.assertIn("已中止索引构建", result.stdout)
            self.assertEqual((root / "web" / "data.js").read_text(encoding="utf-8"), sentinel_web)
            self.assertEqual((root / "dist" / "atlas_ai.json").read_text(encoding="utf-8"), sentinel_ai)


if __name__ == "__main__":
    unittest.main()
