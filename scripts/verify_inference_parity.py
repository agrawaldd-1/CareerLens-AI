"""Verify post-training inference parity between Colab notebook probes and FastAPI ArtifactManager."""

import argparse
import json
import os
import sys
from typing import Optional

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BACKEND_DIR = os.path.join(ROOT_DIR, "backend")
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app.config import get_settings  # noqa: E402
from app.ml.artifact_manager import ArtifactManager  # noqa: E402


def resolve_artifacts_dir(override_dir: Optional[str] = None) -> str:
    """Resolve one canonical absolute artifact directory relative to backend/."""
    if override_dir:
        return os.path.abspath(override_dir)
    settings = get_settings()
    raw = settings.artifacts_dir
    if os.path.isabs(raw):
        return os.path.abspath(raw)
    return os.path.abspath(os.path.join(BACKEND_DIR, raw))


def run_parity_check(artifacts_dir: Optional[str] = None, profile: Optional[str] = None) -> int:
    resolved_dir = resolve_artifacts_dir(artifacts_dir)
    probes_path = os.path.join(resolved_dir, "parity_probes.json")

    if not os.path.exists(probes_path):
        print(f"[BLOCKED] parity_probes.json not found at {probes_path}. Run CareerLens_AI.ipynb first.")
        return 1

    mgr = ArtifactManager()
    mgr.load_artifacts(artifacts_dir=resolved_dir, profile=profile)
    if not mgr.artifacts_loaded or not mgr.manifest_verified:
        print(f"[FAILED] Artifact verification failed: {mgr.unavailable_reason}")
        return 1

    with open(probes_path, "r", encoding="utf-8") as f:
        probes = json.load(f)

    if not isinstance(probes, list) or len(probes) == 0:
        print("[FAILED] parity_probes.json must be a non-empty list of probes.")
        return 1

    required_selectors = set(mgr.available_classifiers()) | {"champion"}
    valid_classes = set(mgr.ordered_classes)

    mismatches = 0
    total_checks = 0
    for probe in probes:
        text = probe.get("text", "")
        expected_map = probe.get("predictions", {})
        missing_selectors = sorted(required_selectors - set(expected_map.keys()))
        if missing_selectors:
            print(f"[FAILED] probe={probe.get('probe_id')} missing selectors: {missing_selectors}")
            return 1

        for selector in sorted(required_selectors):
            exp = expected_map[selector]
            exp_cat = exp.get("predicted_category")
            exp_conf = exp.get("confidence")
            if exp_cat not in valid_classes or not isinstance(exp_conf, (int, float)) or not (0.0 <= exp_conf <= 1.0):
                print(f"[FAILED] probe={probe.get('probe_id')} selector={selector} has invalid expected payload: {exp}")
                return 1

            total_checks += 1
            actual = mgr.classify_resume(text, model_name=selector)
            cat_match = actual["predicted_category"] == exp_cat
            conf_diff = abs(actual["confidence"] - exp_conf)
            if not cat_match or conf_diff > 1e-3:
                mismatches += 1
                print(
                    f"[MISMATCH] probe={probe.get('probe_id')} selector={selector} "
                    f"expected={exp} actual={{'predicted_category': {actual['predicted_category']!r}, 'confidence': {actual['confidence']}}}"
                )

    print(f"Parity check complete: {total_checks - mismatches}/{total_checks} matched ({resolved_dir}).")
    return 0 if mismatches == 0 else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify CareerLens AI notebook/backend inference parity.")
    parser.add_argument("--artifacts-dir", default=None, help="Optional override path to artifacts directory.")
    parser.add_argument("--profile", default=None, choices=["full", "lightweight"], help="Serving profile.")
    args = parser.parse_args()
    return run_parity_check(args.artifacts_dir, profile=args.profile)


if __name__ == "__main__":
    raise SystemExit(main())
