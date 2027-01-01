# CareerLens AI — Final Integration & Acceptance Report

## 1. Installed Full-Training Artifact Bundle
- **Source ZIP:** `C:\Users\DELL\Downloads\careerlens_artifacts.zip` (`284,159,203` bytes)
- **ZIP SHA-256:** `596360b8a8fc7a0c90aef71d8e214f2cdfb89c9d87bac297c5e6a695887916a6`
- **Installed Location:** `backend/artifacts/` (`backend/artifacts_smoke/` preserved separately)
- **Manifest:** `schema_version = 2`, `model_version = "1.1.0"`, `training_status = "COMPLETED"`, `19/19` artifact SHA-256 checksums verified.

## 2. Environment Compatibility
- **Colab Export:** Python `3.13.18`, NumPy `2.4.6`, PyTorch `2.14.1+cu130`, Scikit-learn `1.6.1`, Joblib `1.6.0`, SciPy `1.16.3`, Transformers `5.24.1`, Sentence-Transformers `5.7.0`, Gensim `4.4.0`, Datasets `5.0.1`
- **Local Inference (`backend/.venv`):** Python `3.12.10`, NumPy `2.6.0`, PyTorch `2.16.0+cpu`, Scikit-learn `1.6.1` (pinned in `backend/requirements.txt`), Joblib `1.6.0`, SciPy `1.18.1`, Transformers `5.27.1`, Sentence-Transformers installed for `LOAD_PRETRAINED_SBERT=true`.

## 3. Inference Parity & Endpoint Integration
- **Parity Script (`verify_inference_parity.py --artifacts-dir backend/artifacts`):** **`24/24 matched`** (3 synthetic probes × 8 selectors: `logreg`, `svm`, `ann`, `rnn`, `lstm`, `bilstm`, `distilbert`, `champion`).
- **FastAPI Readiness:** `artifacts_loaded=true`, `manifest_verified=true`, `model_ready=true`, `training_status=COMPLETED`, `is_smoke_artifact=false`, `model_version=1.1.0`, `champion=distilbert`.
- **Database Status:** Local MongoDB (`127.0.0.1:27017`) and `backend/.env` Atlas credentials are not present in this environment; API integration tests ran against `FakeDatabase` (async in-memory test double).

## 4. Memory & Latency Notes
- DistilBERT weights on disk: `268.614 MB`; `all-mpnet-base-v2`: ~`438 MB`. Combined CPU serving requires > `1 GB` RAM; on 512 MB free hosting tiers, use `LOAD_PRETRAINED_SBERT=false` or a lighter classifier.
