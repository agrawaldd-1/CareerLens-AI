"""Verify post-training inference parity between Colab notebook probes and FastAPI ArtifactManager."""

import json
import os
import sys

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BACKEND_DIR = os.path.join(ROOT_DIR, "backend")
sys.path.insert(0, BACKEND_DIR)

from app.config import get_settings  # noqa: E402
from app.ml.artifact_manager import ArtifactManager  # noqa: E402


def main() -> int:
    settings = get_settings()
    artifacts_dir = os.path.abspath(os.path.join(BACKEND_DIR, settings.artifacts_dir))
    probes_path = os.path.join(artifacts_dir, "parity_probes.json")

    if not os.path.exists(probes_path):
        print(f"[BLOCKED] parity_probes.json not found at {probes_path}. Run CareerLens_AI.ipynb first.")
        return 1

    mgr = ArtifactManager()
    mgr.load_artifacts()
    if not mgr.artifacts_loaded or not mgr.manifest_verified:
        print(f"[FAILED] Artifact verification failed: {mgr.unavailable_reason}")
        return 1

    with open(probes_path, "r", encoding="utf-8") as f:
        probes = json.load(f)

    mismatches = 0
    total_checks = 0
    for probe in probes:
        text = probe["text"]
        expected_map = probe["predictions"]
        for selector, exp in expected_map.items():
            total_checks += 1
            actual = mgr.classify_resume(text, model_name=selector)
            cat_match = actual["predicted_category"] == exp["predicted_category"]
            conf_diff = abs(actual["confidence"] - exp["confidence"])
            if not cat_match or conf_diff > 1e-3:
                mismatches += 1
                print(
                    f"[MISMATCH] probe={probe['probe_id']} selector={selector} "
                    f"expected={exp} actual={{'predicted_category': {actual['predicted_category']!r}, 'confidence': {actual['confidence']}}}"
                )

    print(f"Parity check complete: {total_checks - mismatches}/{total_checks} matched.")
    return 0 if mismatches == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
