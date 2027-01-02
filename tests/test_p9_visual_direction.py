"""P9 editorial visual direction and asset prompt compilation tests."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))
from build_asset_queue import build_art_direction, load_visual_direction  # noqa: E402
from build_index import parse_frontmatter  # noqa: E402


class P9VisualDirectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.queue = json.loads((ROOT / "dist" / "asset_production_queue.json").read_text(encoding="utf-8"))
        cls.profiles, cls.overrides = load_visual_direction()
        cls.override_doc = yaml.safe_load((ROOT / "research" / "asset_direction_overrides.yaml").read_text(encoding="utf-8"))

    def test_profiles_define_seven_distinct_modes(self):
        expected = {
            "motion_cover", "fashion_editorial", "structure_detail", "silhouette_poster",
            "material_atmosphere", "hardware_geometry", "motion_triptych",
        }
        self.assertEqual(set(self.profiles), expected)
        for profile_id, profile in self.profiles.items():
            for field in ("label", "purpose", "composition", "camera", "light", "graphic_language", "hierarchy", "prompt_cues"):
                self.assertTrue(profile.get(field), f"{profile_id} missing {field}")

    def test_manual_directions_cover_exactly_the_missing_entries(self):
        missing = set()
        for md in (ROOT / "data").rglob("*.md"):
            meta, _ = parse_frontmatter(md.read_text(encoding="utf-8"))
            if not meta or not meta.get("id"):
                continue
            image_rel = str(meta.get("image_path", ""))
            if image_rel.startswith(".."):
                image_path = (ROOT / "web" / image_rel).resolve()
            else:
                image_path = (ROOT / image_rel).resolve()
            if not image_rel or not image_path.is_file():
                missing.add(meta["id"])
        self.assertEqual(set(self.overrides), missing)
        self.assertEqual(len(self.overrides), 19)

    def test_each_task_has_custom_concept_action_anchors_and_prompt(self):
        self.assertEqual(self.queue["queue_version"], "1.3.0")
        self.assertEqual(self.queue["images_available"], 3)
        self.assertEqual(self.queue["images_missing"], 19)
        self.assertEqual(len(self.queue["tasks"]), 19)
        profiles_used = set()
        for task in self.queue["tasks"]:
            direction = task["brief"]["art_direction"]
            profiles_used.add(direction["profile_id"])
            self.assertTrue(direction["concept"])
            self.assertTrue(direction["action"])
            self.assertTrue(direction["action_phase"])
            self.assertGreaterEqual(len(direction["must_show_anchors"]), 3)
            self.assertLessEqual(len(direction["must_show_anchors"]), 5)
            self.assertIn("明确为成年", direction["positive_prompt_blueprint"])
            self.assertTrue(direction["negative_prompt_blueprint"])
            self.assertIn("发布活动与平台规范", direction["distribution_mark_guidance"])
            self.assertIn("后置添加", direction["typography_production_note"])
            self.assertEqual(direction["status"], "brief_only_not_generated_or_reviewed")
            self.assertIn("不代表", task["brief"]["visual_qc_rubric"]["policy"])
        self.assertEqual(profiles_used, set(self.profiles))

    def test_exposure_level_is_preserved_without_blanket_redesign(self):
        for task in self.queue["tasks"]:
            prompt = task["brief"]["art_direction"]["positive_prompt_blueprint"]
            level = task["brief"]["exposure_level"]
            self.assertIn("不得被擅自增加遮挡", prompt)
            self.assertIn("不得擅自增加开口", prompt)
            if level >= 4:
                self.assertIn("高暴露词条", prompt)
            else:
                self.assertIn("不因成人主题自动提高暴露度", prompt)

    def test_qc_threshold_is_explicit_and_structure_cannot_be_traded_away(self):
        for task in self.queue["tasks"]:
            rubric = task["brief"]["visual_qc_rubric"]
            self.assertEqual(rubric["maximum_score"], 28)
            self.assertGreaterEqual(rubric["minimum_total_score"], 22)
            self.assertGreaterEqual(rubric["minimum_dimension_scores"]["garment_structure_fidelity"], 3)
            self.assertGreaterEqual(rubric["minimum_dimension_scores"]["body_garment_tension"], 3)
            self.assertEqual(len(rubric["dimensions"]), 7)
            self.assertTrue(rubric["hard_failures"])

    def test_uni06_master_art_direction_is_embedded_and_not_counted_as_asset(self):
        task = next(item for item in self.queue["tasks"] if item["entry_id"] == "UNI-06")
        spec = task["brief"]["master_art_direction"]
        self.assertEqual(spec["entry_id"], "UNI-06")
        self.assertEqual(spec["status"], "master_spec_ready_image_pending")
        self.assertEqual(spec["identity_lock"]["character"]["age"], 28)
        self.assertEqual(spec["identity_lock"]["garment_identity"]["exposure_level"], task["brief"]["exposure_level"])
        self.assertIn("opening.side_slit", spec["identity_lock"]["garment_identity"]["distinction_guard"]["side_slit"])
        self.assertIn("不是泳装式高腿口", spec["prompt"]["zh"])
        self.assertTrue(spec["prompt"]["en"])
        self.assertFalse(spec["provenance_and_status"]["image_created"])
        self.assertEqual(self.queue["images_available"], 3)
        self.assertEqual(self.queue["images_missing"], 19)
        required = task["brief"]["master_art_direction"]["quality_gates"]["required_visible_features"]
        self.assertGreaterEqual(len(required), 3)
        self.assertLessEqual(len(required), 7)

    def test_existing_assets_are_not_replaced_or_queued(self):
        existing = {"ANI-01", "ANI-03", "UNI-01"}
        queued = {task["entry_id"] for task in self.queue["tasks"]}
        self.assertFalse(existing & queued)


if __name__ == "__main__":
    unittest.main()
