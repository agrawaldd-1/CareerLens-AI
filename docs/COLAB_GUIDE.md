# CareerLens AI — Google Colab Execution & Artifact Integration Guide

## 1. Smoke Run (Verification)
1. Open [Google Colab](https://colab.research.google.com/) and upload `notebooks/CareerLens_AI.ipynb`.
2. Select **Runtime → Change runtime type → T4 GPU**.
3. Configure Kaggle credentials (`kaggle.json` or `KAGGLE_USERNAME` / `KAGGLE_KEY`).
4. Keep `LIGHTWEIGHT_MODE = True` in Cell 2.
5. Run **Runtime → Run all**.
6. Download `MyDrive/CareerLens_AI/careerlens_artifacts_smoke.zip` to verify the export pipeline (`training_status: "SMOKE_TEST"`).

## 2. Full Training Run (Production Artifacts)
1. Set `LIGHTWEIGHT_MODE = False` in Cell 2.
2. Run **Runtime → Run all** sequentially from top to bottom.
3. Download `MyDrive/CareerLens_AI/careerlens_artifacts.zip` (`training_status: "COMPLETED"`).

## 3. Backend Artifact Integration & Parity Verification
1. Extract the ZIP contents into `backend/artifacts/` so `backend/artifacts/manifest.json` (`schema_version: 2`, `model_version: "1.1.0"`) is present.
2. From the repository root, run post-training inference parity verification:
   ```powershell
   .\backend\.venv\Scripts\python.exe scripts\verify_inference_parity.py
   ```
3. Start the FastAPI backend and verify `GET /ready` reports `"model_ready": true, "artifacts_loaded": true, "manifest_verified": true`.
