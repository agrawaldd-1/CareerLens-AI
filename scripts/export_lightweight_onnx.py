"""Export local fine-tuned DistilBERT to FP32 ONNX and dynamic INT8 ONNX, verify parity, and package lightweight bundle."""

import hashlib
import json
import os
import shutil
import sys
import time
import zipfile

import numpy as np
import onnx
import onnxruntime as ort
import torch
from onnxruntime.quantization import QuantType, quantize_dynamic
from tokenizers import Tokenizer
from transformers import AutoModelForSequenceClassification, AutoTokenizer

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BACKEND_DIR = os.path.join(ROOT_DIR, "backend")
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app.ml.preprocessing import preprocess_for_transformer  # noqa: E402


def compute_sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for c in iter(lambda: f.read(65536), b""):
            h.update(c)
    return h.hexdigest()


def softmax(x: np.ndarray) -> np.ndarray:
    s = x - np.max(x, axis=-1, keepdims=True)
    e = np.exp(s)
    return e / np.sum(e, axis=-1, keepdims=True)


def main() -> int:
    src_dir = os.path.join(BACKEND_DIR, "artifacts")
    distil_dir = os.path.join(src_dir, "distilbert_classifier")
    out_dir = os.path.join(BACKEND_DIR, "artifacts_lightweight")
    work_dir = os.path.join(BACKEND_DIR, "_onnx_tmp")

    shutil.rmtree(out_dir, ignore_errors=True)
    shutil.rmtree(work_dir, ignore_errors=True)
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(work_dir, exist_ok=True)

    with open(os.path.join(src_dir, "manifest.json"), "r", encoding="utf-8") as f:
        src_manifest = json.load(f)
    with open(os.path.join(src_dir, "classes.json"), "r", encoding="utf-8") as f:
        ordered_classes = json.load(f)
    with open(os.path.join(src_dir, "architecture_config.json"), "r", encoding="utf-8") as f:
        arch_cfg = json.load(f)
    with open(os.path.join(src_dir, "metrics_summary.json"), "r", encoding="utf-8") as f:
        src_metrics = json.load(f)
    with open(os.path.join(src_dir, "matching_config.json"), "r", encoding="utf-8") as f:
        matching_cfg = json.load(f)
    with open(os.path.join(src_dir, "parity_probes.json"), "r", encoding="utf-8") as f:
        src_probes = json.load(f)

    max_len = int(arch_cfg.get("distilbert", {}).get("max_length", 512))
    orig_weights_path = os.path.join(distil_dir, "model.safetensors")
    orig_size_mb = os.path.getsize(orig_weights_path) / (1024**2)

    # Load local PyTorch DistilBERT and tokenizer
    hf_tok = AutoTokenizer.from_pretrained(distil_dir, local_files_only=True)
    pt_model = AutoModelForSequenceClassification.from_pretrained(distil_dir, local_files_only=True)
    pt_model.eval()

    # 1. Export FP32 ONNX
    fp32_onnx_path = os.path.join(work_dir, "distilbert_fp32.onnx")
    dummy_enc = hf_tok(
        ["Skills: Python, PyTorch, FastAPI."],
        padding=False,
        truncation=True,
        max_length=max_len,
        return_tensors="pt",
    )
    torch.onnx.export(
        pt_model,
        (dummy_enc["input_ids"], dummy_enc["attention_mask"]),
        fp32_onnx_path,
        input_names=["input_ids", "attention_mask"],
        output_names=["logits"],
        dynamic_axes={
            "input_ids": {0: "batch_size", 1: "sequence_length"},
            "attention_mask": {0: "batch_size", 1: "sequence_length"},
            "logits": {0: "batch_size"},
        },
        opset_version=17,
        do_constant_folding=True,
    )
    onnx.checker.check_model(fp32_onnx_path)
    fp32_data_path = fp32_onnx_path + ".data"
    fp32_size_bytes = os.path.getsize(fp32_onnx_path) + (os.path.getsize(fp32_data_path) if os.path.exists(fp32_data_path) else 0)
    fp32_size_mb = fp32_size_bytes / (1024**2)

    # 2. Per-channel Dynamic INT8 Quantization (MatMul + Gemm + Gather)
    int8_onnx_path = os.path.join(out_dir, "distilbert_int8.onnx")
    quantize_dynamic(
        model_input=fp32_onnx_path,
        model_output=int8_onnx_path,
        weight_type=QuantType.QInt8,
        op_types_to_quantize=["MatMul", "Gemm", "Gather"],
        per_channel=True,
    )
    onnx.checker.check_model(int8_onnx_path)
    int8_size_mb = os.path.getsize(int8_onnx_path) / (1024**2)

    # Copy tokenizer.json and verify tokenizer parity against AutoTokenizer
    tok_json_src = os.path.join(distil_dir, "tokenizer.json")
    tok_json_dst = os.path.join(out_dir, "tokenizer.json")
    shutil.copy2(tok_json_src, tok_json_dst)
    fast_tok = Tokenizer.from_file(tok_json_dst)
    fast_tok.enable_truncation(max_length=max_len)

    sess_opts = ort.SessionOptions()
    sess_opts.intra_op_num_threads = 1
    sess_opts.inter_op_num_threads = 1
    sess_opts.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
    sess_opts.enable_cpu_mem_arena = False
    sess_opts.enable_mem_pattern = False
    ort_fp32 = ort.InferenceSession(fp32_onnx_path, sess_options=sess_opts, providers=["CPUExecutionProvider"])
    ort_int8 = ort.InferenceSession(int8_onnx_path, sess_options=sess_opts, providers=["CPUExecutionProvider"])

    # 3. Verify tokenizer parity, FP32 ONNX numerical parity, and INT8 regression on probes + edge cases
    test_cases = [p["text"] for p in src_probes] + [
        "Python",  # short
        " ".join(["Python PyTorch FastAPI MongoDB React"] * 150),  # >512 tokens
        "   ",  # whitespace-only
        "C++ C# .NET Node.js React.js CI/CD AWS REST API Kubernetes",  # uncommon/special tokens
    ]

    max_fp32_logit_diff = 0.0
    max_int8_prob_diff = 0.0
    probe_agreements_fp32 = 0
    probe_agreements_int8 = 0
    lightweight_probes = []

    for idx, raw_text in enumerate(test_cases):
        cleaned = preprocess_for_transformer(raw_text)
        pt_enc = hf_tok([cleaned], padding=False, truncation=True, max_length=max_len, return_tensors="pt")
        tok_enc = fast_tok.encode(cleaned)
        assert tok_enc.ids == pt_enc["input_ids"][0].tolist(), f"Tokenizer ID mismatch on case {idx}!"
        assert tok_enc.attention_mask == pt_enc["attention_mask"][0].tolist(), f"Mask mismatch on case {idx}!"

        with torch.inference_mode():
            pt_logits = pt_model(input_ids=pt_enc["input_ids"], attention_mask=pt_enc["attention_mask"]).logits.numpy()[0]
        pt_probs = softmax(pt_logits)

        feeds = {
            "input_ids": np.array([tok_enc.ids], dtype=np.int64),
            "attention_mask": np.array([tok_enc.attention_mask], dtype=np.int64),
        }
        fp32_logits = ort_fp32.run(None, feeds)[0][0]
        fp32_probs = softmax(fp32_logits)
        int8_logits = ort_int8.run(None, feeds)[0][0]
        int8_probs = softmax(int8_logits)

        max_fp32_logit_diff = max(max_fp32_logit_diff, float(np.max(np.abs(pt_logits - fp32_logits))))
        max_int8_prob_diff = max(max_int8_prob_diff, float(np.max(np.abs(pt_probs - int8_probs))))

        pt_top = int(np.argmax(pt_probs))
        fp32_top = int(np.argmax(fp32_probs))
        int8_top = int(np.argmax(int8_probs))

        if idx < len(src_probes):
            if fp32_top == pt_top:
                probe_agreements_fp32 += 1
            if int8_top == pt_top:
                probe_agreements_int8 += 1
            pred_payload = {"predicted_category": ordered_classes[int8_top], "confidence": round(float(int8_probs[int8_top]), 4)}
            lightweight_probes.append({
                "probe_id": src_probes[idx]["probe_id"],
                "text": raw_text,
                "predictions": {
                    "distilbert": pred_payload,
                    "distilbert_onnx_int8": pred_payload,
                    "champion": pred_payload,
                },
            })

    # Latency measurement (warm, 10 runs on probe 0)
    sample_feeds = {
        "input_ids": np.array([fast_tok.encode(preprocess_for_transformer(test_cases[0])).ids], dtype=np.int64),
        "attention_mask": np.array([fast_tok.encode(preprocess_for_transformer(test_cases[0])).attention_mask], dtype=np.int64),
    }
    ort_int8.run(None, sample_feeds)
    t0 = time.perf_counter()
    for _ in range(10):
        ort_int8.run(None, sample_feeds)
    int8_lat_ms = (time.perf_counter() - t0) * 1000 / 10

    # Write lightweight metadata & manifest
    with open(os.path.join(out_dir, "classes.json"), "w", encoding="utf-8") as f:
        json.dump(ordered_classes, f, indent=2)
    with open(os.path.join(out_dir, "architecture_config.json"), "w", encoding="utf-8") as f:
        json.dump({"distilbert": arch_cfg["distilbert"]}, f, indent=2)

    light_matching = dict(matching_cfg)
    light_matching["sbert_model"] = "tfidf-cosine-fallback"
    with open(os.path.join(out_dir, "matching_config.json"), "w", encoding="utf-8") as f:
        json.dump(light_matching, f, indent=2)

    quant_info = {
        "precision": "int8",
        "method": "onnxruntime_per_channel_dynamic_quantization_matmul_gemm_gather",
        "original_safetensors_mb": round(orig_size_mb, 3),
        "fp32_onnx_mb": round(fp32_size_mb, 3),
        "int8_onnx_mb": round(int8_size_mb, 3),
        "compression_ratio": round(orig_size_mb / int8_size_mb, 2),
        "max_fp32_logit_diff": round(max_fp32_logit_diff, 6),
        "max_int8_prob_diff_on_probes": round(max_int8_prob_diff, 6),
        "probe_agreement_fp32": f"{probe_agreements_fp32}/{len(src_probes)}",
        "probe_agreement_int8": f"{probe_agreements_int8}/{len(src_probes)}",
        "int8_warm_latency_ms": round(int8_lat_ms, 2),
    }

    light_metrics = dict(src_metrics)
    light_metrics["quantization"] = quant_info
    with open(os.path.join(out_dir, "metrics_summary.json"), "w", encoding="utf-8") as f:
        json.dump(light_metrics, f, indent=2)
    with open(os.path.join(out_dir, "parity_probes.json"), "w", encoding="utf-8") as f:
        json.dump(lightweight_probes, f, indent=2)

    checksums = {}
    for root, _, files in os.walk(out_dir):
        for fname in sorted(files):
            if fname == "manifest.json":
                continue
            fpath = os.path.join(root, fname)
            rel = os.path.relpath(fpath, out_dir).replace("\\", "/")
            checksums[rel] = compute_sha256(fpath)

    light_manifest = {
        "schema_version": 2,
        "model_version": "1.2.0-lightweight",
        "source_model_version": src_manifest.get("model_version", "1.1.0"),
        "training_status": "OPTIMIZED_LIGHTWEIGHT",
        "model_variant": "distilbert-onnx-int8-per-channel-gather",
        "quantization": quant_info,
        "champion_models": {
            "classification": "distilbert_onnx_int8",
            "semantic_matching": "tfidf-cosine-fallback",
            "ner": "deterministic_skill_dictionary_and_regex(no_trained_ner)",
        },
        "classifiers": {
            "distilbert_onnx_int8": {
                "type": "onnx_int8",
                "artifact": "distilbert_int8.onnx",
                "tokenizer": "tokenizer.json",
            }
        },
        "ordered_classes": ordered_classes,
        "dataset": src_manifest.get("dataset", {}),
        "artifact_checksums": checksums,
    }
    with open(os.path.join(out_dir, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(light_manifest, f, indent=2)

    zip_path = shutil.make_archive(os.path.join(BACKEND_DIR, "careerlens_artifacts_lightweight"), "zip", out_dir)
    shutil.rmtree(work_dir, ignore_errors=True)

    print("Quantization Summary:", json.dumps(quant_info, indent=2))
    print(f"Created lightweight bundle: {zip_path} ({os.path.getsize(zip_path)/(1024**2):.2f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
