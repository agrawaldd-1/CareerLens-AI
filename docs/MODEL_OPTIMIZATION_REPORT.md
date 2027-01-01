# CareerLens AI — Low-Memory Model Optimization Report

## 1. Optimization Objective & Honest Outcome
- **Target:** Render Free 512 MB RAM tier (`<= 400 MB` target peak RSS, `512 MB` hard limit).
- **Measured Outcome (Preliminary Windows CPU):**
  - Complete FastAPI process in `INFERENCE_PROFILE=lightweight` (`onnxruntime` INT8 DistilBERT + `tfidf-cosine-fallback`, zero `torch`/`transformers` imported):
    - **Startup:** `4.84 s`
    - **RSS after startup:** `320.1 MB` (`peak_rss_mb: 403.7 MB`, `private_mb: 509.5 MB`)
    - **Peak RSS after inference (long 512-tok input):** **`416.4 MB` RSS** (`private_mb: 640.2 MB`)
- **Assessment:** **CONDITIONAL / NEEDS LINUX VERIFICATION.** Windows RSS (`416.4 MB`) is below `512 MB` but exceeds the `<= 400 MB` target, and Windows private bytes (`640.2 MB`) exceed `512 MB`. Linux cgroup RSS behavior must be verified before treating Render 512 MB Free as production-safe; a **1 GB+ RAM** host is recommended for comfortable headroom.

## 2. DistilBERT ONNX Export & Dynamic INT8 Quantization
- **Source:** Local fine-tuned DistilBERT (`backend/artifacts/distilbert_classifier`, `model_version=1.1.0`).
- **Quantization Method:** `onnxruntime.quantization.quantize_dynamic` (`QuantType.QInt8`, `op_types_to_quantize=["MatMul", "Gemm"]`).
- **Measured Sizes & Compression:**
  - Original PyTorch `model.safetensors`: **`255.49 MB`**
  - Exported FP32 ONNX (+ external data): **`256.306 MB`**
  - Quantized INT8 ONNX (`distilbert_int8.onnx`): **`132.976 MB`** (**`1.92x`** compression vs safetensors)
  - Lightweight ZIP (`careerlens_artifacts_lightweight.zip`): **`108.37 MB`**

## 3. Parity, Latency & Accuracy Notes
- **FP32 ONNX vs PyTorch Logits:** `max_fp32_logit_diff = 1e-6`, `probe_agreement_fp32 = 3/3`.
- **INT8 ONNX vs PyTorch Probes:** `probe_agreement_int8 = 3/3`, `max_int8_prob_diff_on_probes = 0.03189`.
- **Tokenizer Parity:** `tokenizers.Tokenizer` (`tokenizer.json`, `<1.0.0`) matched `AutoTokenizer` IDs and attention masks identically across all 3 synthetic probes + 4 edge cases (short, >512 tokens, whitespace, technical symbols `C++`, `C#`, `.NET`, `CI/CD`).
- **Latencies (`backend/.venv_lightweight`):** Cold classify (short) `16.0 ms`, Warm classify (long 512-tok) `518.3 ms`, Warm ONNX session (probe) `22.63 ms`, Full analysis (`tfidf-cosine-fallback`) `29.8 ms`.
- **Full-Dataset Regression Limitation:** Full `Validation=356` / `Test=354` INT8 accuracy/macro-F1 regression could not run locally because `snehaanbhawal/resume-dataset` is not cached locally without Kaggle credentials; optional Section 18 was added to `notebooks/CareerLens_AI.ipynb` for Colab execution.

## 4. Semantic Model Decision in Lightweight Mode
- Because INT8 DistilBERT alone already reaches `416.4 MB` Peak RSS, adding quantized MiniLM or MPNet SBERT would exceed `512 MB`. Therefore, `lightweight` profile uses **`tfidf-cosine-fallback`** (`LOAD_PRETRAINED_SBERT=false`) and never claims SBERT is active.
