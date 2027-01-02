"""P10 UNI-06 qipao master art-direction and side-slit taxonomy tests."""
from __future__ import annotations

import re
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def frontmatter(path: Path):
    text = path.read_text(encoding="utf-8")
    match = re.match(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|$)", text, re.S)
    if not match:
        raise AssertionError(f"Missing frontmatter: {path}")
    return yaml.safe_load(match.group(1)), text[match.end():]


class UNI06MasterArtDirectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entry, cls.body = frontmatter(ROOT / "data/02-uniform/UNI-06-china-dress.md")
        cls.tags = yaml.safe_load((ROOT / "schemas/tags.yaml").read_text(encoding="utf-8"))
        cls.spec = yaml.safe_load((ROOT / "research/asset_pilots/UNI-06-master-art-direction.yaml").read_text(encoding="utf-8"))

    def test_side_slit_is_a_registered_opening_not_high_leg_silhouette(self):
        opening = next(x for x in self.tags["structure_dimensions"]["opening"]["items"] if x["id"] == "opening.side_slit")
        self.assertIn("不等同于泳装/连体衣的高腿口轮廓", opening["description"])
        self.assertIn("opening.side_slit", self.entry["tags_opening"])
        self.assertIn("closure.pankou", self.entry["tags_closure"])
        self.assertNotIn("sil.highleg", self.entry["tags_silhouette"])
        self.assertNotIn("cut.highleg", self.entry["tags_cut"])

    def test_skirt_slits_are_not_misclassified_as_high_leg_silhouettes(self):
        for filename in ("UNI-04-nun-outfit.md", "UNI-06-china-dress.md"):
            entry, _ = frontmatter(ROOT / "data/02-uniform" / filename)
            self.assertNotIn("sil.highleg", entry["tags_silhouette"], filename)
            self.assertNotIn("cut.highleg", entry["tags_cut"], filename)
            self.assertIn("opening.side_slit", entry["tags_opening"], filename)
        for filename in ("UNI-03-nurse-uniform.md", "UNI-05-office-lady.md"):
            entry, _ = frontmatter(ROOT / "data/02-uniform" / filename)
            self.assertNotIn("sil.highleg", entry["tags_silhouette"], filename)
            self.assertNotIn("cut.highleg", entry["tags_cut"], filename)

    def test_master_spec_has_machine_readable_taxonomy_and_orientation_contract(self):
        contract = self.spec["taxonomy_contract"]
        self.assertIn("closure.pankou", contract["tags_closure"])
        self.assertIn("opening.side_slit", contract["tags_opening"])
        self.assertIn("sil.halterneck", contract["tags_silhouette"])
        self.assertIn("画面左侧", contract["orientation_contract"]["front_view_projection"])
        self.assertIn("closure.pankou", contract["visual_evidence"])
        self.assertTrue(any("镜像" in item for item in self.spec["quality_gates"]["hard_failures"]))

    def test_historical_identity_and_contemporary_modifications_are_separated(self):
        identity = self.spec["identity_lock"]["garment_identity"]
        self.assertIn("不能声称", identity["historical_reference"])
        self.assertIn("halter", identity["selected_variant"])
        self.assertTrue(any("后颈固定带" in item for item in self.spec["construction_lock"]["collar_and_halter"]))
        self.assertEqual(identity["exposure_level"], 3)
        self.assertIn("opening.side_slit", identity["distinction_guard"]["side_slit"])
        self.assertIn("sil.highleg", identity["distinction_guard"]["high_leg"])

    def test_pose_has_single_action_and_explicit_weight_transfer(self):
        motion = self.spec["story_and_kinematics"]
        self.assertTrue(motion["primary_action"])
        support = motion["support_and_weight"]
        self.assertIn("右脚", support["weight_bearing_foot"])
        self.assertIn("左脚", support["trailing_foot"])
        self.assertIn("胸廓", support["ribcage"])

    def test_prompt_and_qc_lock_all_major_construction_features(self):
        prompt = self.spec["prompt"]
        for phrase in ("三枚", "钥匙孔", "后背", "侧开衩", "高腿口"):
            self.assertIn(phrase, prompt["zh"])
        gates = self.spec["quality_gates"]
        self.assertGreaterEqual(len(gates["required_visible_features"]), 3)
        self.assertTrue(any("sil.highleg" in item for item in gates["hard_failures"]))
        self.assertFalse(self.spec["provenance_and_status"]["image_created"])

    def test_legacy_high_slit_alias_and_external_side_slit_mapping_are_explicit(self):
        aliases = [a for a in self.tags["governance"]["aliases"] if a["term"] == "高开叉"]
        self.assertEqual(aliases, [])  # Bare term is context-dependent; use entry-scoped phrases instead.
        self.assertIn("高开叉旗袍", self.entry["aliases"])
        swimsuit, _ = frontmatter(ROOT / "data/03-swimwear/SWM-04-front-zip-swimsuit.md")
        self.assertTrue(any("高开叉泳装" in term for term in swimsuit.get("aliases", []) + [swimsuit.get("name_zh", "")]))
        side_slit_alias = next(a for a in self.tags["governance"]["aliases"] if a["term"] == "侧开衩")
        self.assertEqual(side_slit_alias["target"], "opening.side_slit")
        mapping = yaml.safe_load((ROOT / "research/external_tag_mappings.json").read_text(encoding="utf-8"))
        item = next(m for m in mapping["mappings"] if m["entry_id"] == "UNI-06")
        self.assertEqual(item["internal_id"], "opening.side_slit")
        self.assertEqual(item["external_tag"], "side_slit")
        self.assertIn("hip_vent", " ".join(item["exclude_or_review_separately"]))
        entry_tags = self.entry["danbooru_tags"]
        self.assertIn("side_slit", entry_tags)
        self.assertNotIn("high_slit", entry_tags)

    def test_exported_prompt_pack_matches_master_spec_and_does_not_claim_an_image(self):
        import json
        result = __import__("subprocess").run(
            [__import__("sys").executable, str(ROOT / "scripts/export_uni06_prompt_pack.py")],
            cwd=ROOT, text=True, capture_output=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        pack = json.loads((ROOT / "dist/UNI-06-image-prompt-pack.json").read_text(encoding="utf-8"))
        self.assertEqual(pack["master_spec_version"], self.spec["spec_version"])
        self.assertEqual(pack["taxonomy_contract"], self.spec["taxonomy_contract"])
        self.assertFalse(pack["provenance_and_status"]["image_created"])
        self.assertIn("closure.pankou", pack["taxonomy_contract"]["tags_closure"])

    def test_entry_body_explains_material_and_design_variant_boundaries(self):
        self.assertIn("现代成人主题旗袍改款", self.body)
        self.assertIn("蕾丝与 PVC", self.body)
        self.assertIn("opening.side_slit", self.body)


if __name__ == "__main__":
    unittest.main()
