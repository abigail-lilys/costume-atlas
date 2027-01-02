#!/usr/bin/env python3
"""Export the reviewed UNI-06 master art direction into a compact prompt pack."""
from __future__ import annotations

import json
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "research" / "asset_pilots" / "UNI-06-master-art-direction.yaml"
OUTPUT = ROOT / "dist" / "UNI-06-image-prompt-pack.json"
REQUIRED = (
    "identity_lock",
    "taxonomy_contract",
    "camera_and_composition",
    "lighting_and_color",
    "prompt",
    "quality_gates",
    "provenance_and_status",
)


def main() -> int:
    spec = yaml.safe_load(SOURCE.read_text(encoding="utf-8"))
    missing = [key for key in REQUIRED if key not in spec]
    if missing:
        raise SystemExit(f"ERROR: UNI-06 master spec missing required sections: {', '.join(missing)}")
    if not spec.get("prompt", {}).get("zh") or not spec.get("prompt", {}).get("en"):
        raise SystemExit("ERROR: both zh and en prompt variants are required")
    if spec.get("provenance_and_status", {}).get("image_created") is not False:
        raise SystemExit("ERROR: this exporter expects a prompt-stage spec; update asset lifecycle deliberately")

    pack = {
        "pack_version": "1.0.0",
        "entry_id": "UNI-06",
        "master_spec_version": spec.get("spec_version"),
        "status": spec.get("status"),
        "identity_lock": spec["identity_lock"],
        "taxonomy_contract": spec["taxonomy_contract"],
        "camera_and_composition": spec["camera_and_composition"],
        "lighting_and_color": spec["lighting_and_color"],
        "prompt": spec["prompt"],
        "quality_gates": spec["quality_gates"],
        "provenance_and_status": spec["provenance_and_status"],
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(pack, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"OK: {OUTPUT.relative_to(ROOT)} | spec {pack['master_spec_version']} | image_created=false")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
