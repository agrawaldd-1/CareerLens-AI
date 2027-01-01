# CareerLens AI — Low-Memory Model Optimization Report

## 1. Phase 17.1 Baseline & Rejected Gather INT8
- Inspecting the initial `MatMul+Gemm` INT8 ONNX model (`132.97 MB`) showed `89.42 MB` remained FP32 in `distilbert.embeddings.word_embeddings.weight` (`Gather` op).
- Quantizing `Gather` (`distilbert-onnx-int8-per-channel-gather`, `64.989 MB`, `3.93x`) passed 3 synthetic probes but **collapsed on the 356-sample Colab validation split**:
  - Val Accuracy: **`2.81%`** (vs `83.71%` original PyTorch), Macro F1: **`0.39%`**, Top-1 Agreement: **`3.09%`** → **REJECTED & QUARANTINED** (`backend/artifacts_rejected_gather_int8/`). `ArtifactManager` explicitly blocks `distilbert-onnx-int8-per-channel-gather` from loading.

## 2. Phase 18 Colab Recovery & Validation Results (`356` Validation Samples)
From `onnx_recovery_validation.json` (fresh FP32 ONNX export, `MatMul + Gemm` only, no `Gather` quantization):

| Candidate | Size (MB) | Val Accuracy | Macro Precision | Macro Recall | Macro F1 | Weighted F1 | FP32 Agreement | Latency (ms) | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Original PyTorch FP32 | 255.49 | 83.71% | 76.81% | 76.78% | 75.55% | 82.14% | 100.00% | 19.97 (GPU) | Baseline |
| `ONNX_FP32` | 255.62 | 83.71% | 76.81% | 76.78% | 75.55% | 82.14% | 100.00% | 892.95 | PASS |
| `INT8_STANDARD` | 132.49 | 83.43% | 76.76% | 76.46% | 75.37% | 82.05% | 96.63% | 496.66 | PASS |
| `INT8_PER_CHANNEL` | 132.69 | 2.25% | 0.18% | 2.20% | 0.33% | 0.33% | 2.53% | 493.92 | FAIL |
| **`UINT8_STANDARD` (Selected)** | **132.49** | **83.71%** | **77.19%** | **76.68%** | **75.62%** | **82.39%** | **96.35%** | **628.21** | **PASS** |

- **Selected Variant:** `distilbert-onnx-uint8-standard` (`distilbert_uint8.onnx`, `138,924,906` bytes / `132.49 MB`, SHA-256 `8e1d89b7e0d7db8e560f4205f097f5c138521ce498adbc8b38ac5ae5df5d6db1`, `1.93x` compression vs `255.49 MB` safetensors).
- **Held-Out Test Set (`354` samples, reported from Colab final test evaluation; `final_test_report.json` was not present on disk locally):**
  - Original PyTorch: Accuracy `83.90%`, Macro F1 `77.42%`, Weighted F1 `82.37%`
  - `UINT8_STANDARD`: Accuracy **`83.90%`** (`0.0` pp drop), Macro Precision `76.99%`, Macro Recall `78.77%`, Macro F1 **`77.49%`**, Weighted F1 **`82.46%`**, Agreement **`98.31%`** (`98.3050847%`), Max Prob Diff `0.221534`, Low-confidence warning changes `7`, Gate: **`PASS`**.
  - Note: Probabilities are raw softmax outputs and are not presented as calibrated certainty.

## 3. Phase 18.4 Complete FastAPI Runtime & RAM Benchmark (Windows Preliminary)
Measured in an isolated `backend/.venv_lightweight` process (`INFERENCE_PROFILE=lightweight`, `ORT_SEQUENTIAL`, `ONNX_ENABLE_CPU_MEM_ARENA=false`, `ONNX_ENABLE_MEM_PATTERN=false`, `ONNX_INTRA_OP_THREADS=1`, `ONNX_INTER_OP_THREADS=1`, `MAX_CONCURRENT_INFERENCES=1`, `LOAD_PRETRAINED_SBERT=false`, `torch=false`, `transformers=false`, `sentence_transformers=false`):

| Scenario | Working Set RSS (MB) | Private Memory (MB) | OS Peak RSS (MB) | Latency / Duration |
|---|---:|---:|---:|---|
| Pre-import baseline | 16.32 | 9.78 | — | — |
| 1. Startup (`load_artifacts`) | 318.45 | 507.87 | 401.20 | 5,326.95 ms |
| 2. Idle | 318.45 | 507.87 | 401.20 | — |
| 3. Short inference | 319.50 | 508.24 | 401.20 | 48.67 ms |
| 4. Max 512-token inference | 319.60 | 508.24 | 401.20 | 758.28 ms |
| 5. 20× repeated inferences | 319.67 | 508.24 | 401.20 | 640.43 ms mean (p95: 1,481.53 ms) |
| 6. 4× concurrent inferences (serialized) | 320.11 | 508.70 | 401.20 | 177.35 ms total |
| 7. PDF upload & parse | 319.81 | 508.26 | 401.20 | 12.25 ms |
| 8. DOCX upload & parse | 328.06 | 516.32 | 401.20 | 32.19 ms |
| 9. Complete Resume–JD analysis (`tfidf-cosine-fallback`) | 319.00 | 507.53 | 401.20 | 40.77 ms |

> **Important:** Because Windows lacks a non-Docker Linux cgroup in this environment, these figures are preliminary. Steady-state RSS (`318.45–328.06 MB`) is below `400 MB`, but startup OS Peak RSS (`401.20 MB`) and Windows Private Commit (`507.53–516.32 MB`) sit close to Render Free's `512 MB` hard limit. Linux cgroup verification on Render is mandatory before production sign-off.
