# CareerLens AI — Google Colab Execution & Artifact Integration Guide

## 1. Smoke Run (Completed & Verified)
1. Keep `LIGHTWEIGHT_MODE = True` in Cell 2 of `notebooks/CareerLens_AI.ipynb`.
2. Run **Runtime → Run all** on T4 GPU.
3. Exports `careerlens_artifacts_smoke.zip` (`training_status: "SMOKE_TEST"`) and `careerlens_mlflow_smoke.db` to Google Drive.
4. Extract into `backend/artifacts_smoke/` (never overwrite `backend/artifacts/`) and verify:
   ```powershell
   .\backend\.venv\Scripts\python.exe scripts\verify_inference_parity.py --artifacts-dir backend/artifacts_smoke
   ```

## 2. Full Training Run (Production Artifacts)
1. Set `LIGHTWEIGHT_MODE = False` in Cell 2 (`ANN=20`, `RNN/LSTM/BiLSTM=14`, `MAX_SEQ_LEN=384`, `DistilBERT=4`, `MAX_BERT_LEN=512`).
2. Run **Runtime → Run all** sequentially from top to bottom.
3. Download `MyDrive/CareerLens_AI/careerlens_artifacts.zip` (`training_status: "COMPLETED"`) and verify `careerlens_mlflow_full.db` backup.

## 3. Backend Artifact Integration & Parity Verification
1. Extract `careerlens_artifacts.zip` into `backend/artifacts/` so `backend/artifacts/manifest.json` (`schema_version: 2`, `model_version: "1.1.0"`) is present.
2. From the repository root, run:
   ```powershell
   .\backend\.venv\Scripts\python.exe scripts\verify_inference_parity.py
   ```
3. Start the FastAPI backend and verify `GET /ready` reports `"model_ready": true, "is_smoke_artifact": false, "training_status": "COMPLETED"`.

## 4. Section 18: Lightweight ONNX INT8 Evaluation Audit (No Retraining)
1. Upload `backend/careerlens_artifacts_lightweight.zip` (`SHA-256: 911afd289b68e31ee6ef8235175a01ab9c0f086bcbec3193beefe5fbbb4f2efa`) to Google Drive at `MyDrive/CareerLens_AI/careerlens_artifacts_lightweight.zip` alongside `careerlens_artifacts.zip`.
2. Open `notebooks/CareerLens_AI.ipynb` in a fresh Google Colab runtime (with Kaggle credentials configured for `snehaanbhawal/resume-dataset`).
3. Execute **only the Section 18 code cell** (it installs any missing packages, verifies both ZIP hashes and all manifest checksums, reproduces `Train=1771, Validation=356, Test=354`, compares PyTorch DistilBERT vs. the exact `distilbert_int8.onnx`, enforces the quality gates, and runs held-out test evaluation if gates pass).
4. Inspect `MyDrive/CareerLens_AI/optimization_evaluation.json` for the final validation/test metrics.
