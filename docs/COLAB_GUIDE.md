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
