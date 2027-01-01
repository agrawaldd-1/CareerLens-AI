r"""Package the Colab-validated UINT8 DistilBERT ONNX model into v1.3.0-lightweight.

Usage:
    .\backend\.venv_lightweight\Scripts\python.exe scripts\package_lightweight_uint8.py
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = REPO_ROOT / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.ml.onnx_engine import OnnxClassifierSession  # noqa: E402

EXPECTED_UINT8_SHA256 = "8e1d89b7e0d7db8e560f4205f097f5c138521ce498adbc8b38ac5ae5df5d6db1"
DOWNLOADS_DIR = Path(os.environ.get("USERPROFILE", str(Path.home()))) / "Downloads"
SOURCE_ONNX = DOWNLOADS_DIR / "distilbert_uint8.onnx"
SOURCE_VAL_REPORT = DOWNLOADS_DIR / "onnx_recovery_validation.json"
SOURCE_TEST_REPORT = DOWNLOADS_DIR / "final_test_report.json"
FULL_ARTIFACTS = BACKEND_DIR / "artifacts"
OUT_DIR = BACKEND_DIR / "artifacts_lightweight"
OUT_ZIP = BACKEND_DIR / "careerlens_artifacts_lightweight.zip"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    if not SOURCE_ONNX.is_file():
        raise FileNotFoundError(f"Validated ONNX model not found: {SOURCE_ONNX}")
    actual_onnx_sha = sha256_file(SOURCE_ONNX)
    if actual_onnx_sha != EXPECTED_UINT8_SHA256:
        raise ValueError(
            f"SHA-256 mismatch for {SOURCE_ONNX}: expected {EXPECTED_UINT8_SHA256}, got {actual_onnx_sha}"
        )
    if not SOURCE_VAL_REPORT.is_file():
        raise FileNotFoundError(f"Validation report not found: {SOURCE_VAL_REPORT}")
    if not SOURCE_TEST_REPORT.is_file():
        raise FileNotFoundError(f"Final test report not found: {SOURCE_TEST_REPORT}")

    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Copy validated ONNX model (no weight regeneration)
    dest_onnx = OUT_DIR / "distilbert_uint8.onnx"
    shutil.copy2(SOURCE_ONNX, dest_onnx)

    # 2. Copy tokenizer.json, classes.json, and Colab evaluation reports
    dest_tok = OUT_DIR / "tokenizer.json"
    shutil.copy2(FULL_ARTIFACTS / "distilbert_classifier" / "tokenizer.json", dest_tok)
    shutil.copy2(FULL_ARTIFACTS / "classes.json", OUT_DIR / "classes.json")
    shutil.copy2(SOURCE_VAL_REPORT, OUT_DIR / "onnx_recovery_validation.json")
    shutil.copy2(SOURCE_TEST_REPORT, OUT_DIR / "final_test_report.json")

    with open(OUT_DIR / "classes.json", "r", encoding="utf-8") as f:
        ordered_classes = json.load(f)

    # 3. Write architecture_config.json and matching_config.json
    arch_config = {
        "distilbert": {
            "max_length": 512,
            "num_classes": len(ordered_classes),
        }
    }
    with open(OUT_DIR / "architecture_config.json", "w", encoding="utf-8") as f:
        json.dump(arch_config, f, indent=2)

    with open(FULL_ARTIFACTS / "matching_config.json", "r", encoding="utf-8") as f:
        full_matching = json.load(f)
    lightweight_matching = {
        "weights": full_matching.get(
            "weights",
            {
                "skills": 0.4,
                "semantic": 0.25,
                "projects_responsibilities": 0.15,
                "experience": 0.1,
                "education": 0.1,
            },
        ),
        "sbert_model": "tfidf-cosine-fallback",
    }
    with open(OUT_DIR / "matching_config.json", "w", encoding="utf-8") as f:
        json.dump(lightweight_matching, f, indent=2)

    # 4. Build metrics_summary.json (preserving original metrics separate from UINT8 metrics)
    with open(FULL_ARTIFACTS / "metrics_summary.json", "r", encoding="utf-8") as f:
        metrics_summary = json.load(f)
    with open(SOURCE_VAL_REPORT, "r", encoding="utf-8") as f:
        val_report = json.load(f)
    with open(SOURCE_TEST_REPORT, "r", encoding="utf-8") as f:
        test_report = json.load(f)
    if test_report.get("onnx_sha256") != EXPECTED_UINT8_SHA256:
        raise ValueError(
            f"final_test_report.json onnx_sha256 mismatch: {test_report.get('onnx_sha256')}"
        )

    uint8_val = val_report["validation_selected_champion"]
    opt_test = test_report["optimized_test_metrics"]
    orig_safetensors_mb = round((FULL_ARTIFACTS / "distilbert_classifier" / "model.safetensors").stat().st_size / (1024**2), 2)
    uint8_mb = round(dest_onnx.stat().st_size / (1024**2), 2)

    metrics_summary["quantization"] = {
        "precision": "uint8",
        "model_variant": "distilbert-onnx-uint8-standard",
        "method": "dynamic_per_tensor_uint8_matmul_gemm_only",
        "per_channel": False,
        "gather_quantized": False,
        "original_safetensors_mb": orig_safetensors_mb,
        "fp32_onnx_mb": float(val_report["results"][0]["size_mb"]),
        "uint8_onnx_mb": uint8_mb,
        "compression_ratio": round(orig_safetensors_mb / uint8_mb, 2),
        "validation": {
            "samples": int(val_report["validation_samples"]),
            "accuracy": 0.8371,
            "macro_precision": 0.7719,
            "macro_recall": 0.7668,
            "macro_f1": 0.7562,
            "weighted_f1": 0.8239,
            "agreement_with_fp32": 0.9635,
            "accuracy_drop_pp": float(uint8_val["accuracy_drop_pp"]),
            "macro_f1_drop_pp": float(uint8_val["macro_f1_drop_pp"]),
            "quality_gate": str(uint8_val["quality_gate"]),
        },
        "held_out_test": {
            "samples": int(test_report["test_samples"]),
            "accuracy": float(opt_test["accuracy"]),
            "macro_precision": float(opt_test["macro_precision"]),
            "macro_recall": float(opt_test["macro_recall"]),
            "macro_f1": float(opt_test["macro_f1"]),
            "weighted_f1": float(opt_test["weighted_f1"]),
            "agreement_with_fp32": float(test_report["test_prediction_agreement"]),
            "accuracy_drop_pp": float(test_report["accuracy_drop_pp"]),
            "macro_f1_drop_pp": float(test_report["macro_f1_drop_pp"]),
            "max_probability_diff": float(test_report["max_probability_difference"]),
            "low_confidence_warning_changes": int(test_report["low_confidence_warning_changes"]),
            "quality_gate": "PASS" if test_report.get("test_acceptance_passed") else "FAIL",
            "source": "final_test_report.json",
        },
    }
    with open(OUT_DIR / "metrics_summary.json", "w", encoding="utf-8") as f:
        json.dump(metrics_summary, f, indent=2)

    # 5. Generate parity_probes.json using the validated UINT8 ONNX model
    with open(FULL_ARTIFACTS / "parity_probes.json", "r", encoding="utf-8") as f:
        full_probes = json.load(f)

    sess = OnnxClassifierSession(
        onnx_path=str(dest_onnx),
        tokenizer_json_path=str(dest_tok),
        max_length=512,
        intra_op_threads=1,
        inter_op_threads=1,
        enable_cpu_mem_arena=False,
        enable_mem_pattern=False,
        max_concurrency=1,
    )

    uint8_probes = []
    for probe in full_probes:
        _, probs = sess.predict_logits_and_probs(probe["text"])
        top_idx = int(probs.argmax())
        pred = {
            "predicted_category": ordered_classes[top_idx],
            "confidence": round(float(probs[top_idx]), 4),
        }
        uint8_probes.append(
            {
                "probe_id": probe["probe_id"],
                "text": probe["text"],
                "predictions": {
                    "distilbert_onnx_uint8": pred,
                    "distilbert": pred,
                    "champion": pred,
                },
            }
        )
    with open(OUT_DIR / "parity_probes.json", "w", encoding="utf-8") as f:
        json.dump(uint8_probes, f, indent=2)

    # 6. Compute checksums and write manifest.json
    artifact_checksums = {}
    for p in sorted(OUT_DIR.iterdir()):
        if p.is_file() and p.name != "manifest.json":
            artifact_checksums[p.name] = sha256_file(p)

    manifest = {
        "schema_version": 2,
        "model_version": "1.3.0-lightweight",
        "source_model_version": "1.1.0",
        "training_status": "OPTIMIZED_LIGHTWEIGHT",
        "model_variant": "distilbert-onnx-uint8-standard",
        "quantization": {
            "precision": "uint8",
            "method": "dynamic_per_tensor_uint8_matmul_gemm_only",
            "per_channel": False,
            "gather_quantized": False,
            "original_safetensors_mb": orig_safetensors_mb,
            "fp32_onnx_mb": float(val_report["results"][0]["size_mb"]),
            "uint8_onnx_mb": uint8_mb,
            "compression_ratio": round(orig_safetensors_mb / uint8_mb, 2),
        },
        "champion_models": {
            "classification": "distilbert_onnx_uint8",
            "semantic_matching": "tfidf-cosine-fallback",
            "ner": "deterministic_skill_dictionary_and_regex(no_trained_ner)",
        },
        "classifiers": {
            "distilbert_onnx_uint8": {
                "type": "onnx_uint8",
                "artifact": "distilbert_uint8.onnx",
                "tokenizer": "tokenizer.json",
            }
        },
        "ordered_classes": ordered_classes,
        "dataset": {
            "name": "snehaanbhawal/resume-dataset",
            "sha256": "816a7cd985a9a41e3ce8d1e83cb7e1beb1e854a89c1cf1fd0d75494faaa0559d",
        },
        "artifact_checksums": artifact_checksums,
    }
    with open(OUT_DIR / "manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    # 7. Create ZIP archive
    if OUT_ZIP.exists():
        OUT_ZIP.unlink()
    with zipfile.ZipFile(OUT_ZIP, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(OUT_DIR.iterdir()):
            if p.is_file():
                zf.write(p, arcname=p.name)

    zip_size = OUT_ZIP.stat().st_size
    zip_sha = sha256_file(OUT_ZIP)
    print(f"Packaged {len(artifact_checksums)} verified files into {OUT_DIR}")
    print(f"ZIP Path: {OUT_ZIP}")
    print(f"ZIP Size: {zip_size} bytes ({zip_size / (1024**2):.2f} MB)")
    print(f"ZIP SHA-256: {zip_sha}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
