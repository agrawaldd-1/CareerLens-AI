# CareerLens AI — Low-Memory Model Optimization Report

## 1. Phase 17.1 Baseline Audit (`distilbert_int8.onnx` v1.1.0)
- Inspecting the initial `MatMul+Gemm` INT8 ONNX model (`132.97 MB`) revealed:
  - `INT8`: 76 tensors (`41.08 MB`)
  - `FLOAT` (FP32): 110 tensors (**`91.16 MB`**), of which **`89.42 MB`** was `distilbert.embeddings.word_embeddings.weight` `[30522, 768]` (excluded because embedding lookup is a `Gather` op) + `1.50 MB` `position_embeddings.weight`.

## 2. Phase 17.2 Compression Experiments (Measured on 3 Synthetic Probes)
| Candidate | Size (MB) | Compression vs 255.49 MB | Probe Agreement | Max Prob Diff | Warm Latency (ms) | Decision |
|---|---:|---:|---:|---:|---:|---|
| `int8_matmul_gemm` | 132.97 | 1.92x | 3/3 | 0.03189 | 28.52 | Baseline |
| `int8_matmul_gemm_gather` | 64.78 | 3.94x | 3/3 | 0.03631 | 33.81 | Viable |
| **`int8_per_channel_gather`** | **64.989** | **3.93x** | **3/3** | **0.03030** | **21.05–35.40** | **SELECTED** |
| `int4_matmul_only` | 115.71 | 2.21x | 2/3 (FAIL) | 0.05097 | 145.17 | Rejected |
| `mixed_int4_matmul_int8_gather` | 47.52 | 5.38x | 2/3 (FAIL) | 0.05150 | 117.95 | Rejected |

## 3. Phase 17.3 Runtime & Memory Optimization (`int8_per_channel_gather`)
- **CPU Memory Arena Impact (10× 512-token inferences in `.venv_lightweight`):**
  - `enable_cpu_mem_arena=True, enable_mem_pattern=True`: `418.1 MB` Peak RSS (`704.8 MB` private).
  - **`enable_cpu_mem_arena=False, enable_mem_pattern=False, ORT_SEQUENTIAL, threads=1, MAX_CONCURRENT_INFERENCES=1`:** **`333.2 MB` Peak RSS** (`254.1 MB` steady RSS, `442.6 MB` private).
- **Sustained & Concurrent Benchmark (`v1.2.0-lightweight`, `52.16 MB` ZIP):**
  - Startup (`3.80 s`): `253.3 MB` RSS (`268.8 MB` peak)
  - Idle: `253.3 MB` RSS
  - After 20× 512-token classifications (`582.1 ms` avg): `254.6 MB` RSS (`333.6 MB` peak)
  - After 4× concurrent 512-token classifications (serialized): `254.6 MB` RSS (**`334.0 MB` peak**)
  - After complete Resume–JD analysis (`26.3 ms`, `tfidf-cosine-fallback`): `254.9 MB` RSS (**`334.0 MB` peak**, `443.0 MB` private)

## 4. Limitations & Colab Validation Gate
- **Windows vs. Linux:** This host has no non-Docker Linux distro (WSL2 only lists `docker-desktop`), so `334.0 MB` Peak RSS is a preliminary Windows measurement; Linux cgroup RSS must be confirmed on Render.
- **Full-Dataset Accuracy Gate:** `snehaanbhawal/resume-dataset` is not cached locally without Kaggle credentials; run Section 18 of `notebooks/CareerLens_AI.ipynb` in Colab to verify `val_acc_drop <= 0.02`, `val_macro_f1_drop <= 0.02`, and `top1_agreement >= 0.95` on the complete `Validation=356` and `Test=354` splits.
