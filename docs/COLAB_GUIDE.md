# CareerLens AI — Google Colab Execution Guide

1. Open [Google Colab](https://colab.research.google.com/) and upload `notebooks/CareerLens_AI.ipynb`.
2. Select **Runtime → Change runtime type → T4 GPU** (recommended for DistilBERT & BiLSTM).
3. Configure Kaggle credentials in Colab (`kaggle.json` or `KAGGLE_USERNAME` / `KAGGLE_KEY`) so `kagglehub.dataset_download("snehaanbhawal/resume-dataset")` succeeds.
4. Set `LIGHTWEIGHT_MODE = True` for a fast ~5–10 min verification run, or `False` for full-epoch training.
5. Run **Runtime → Run all** sequentially from top to bottom.
6. When complete, download `careerlens_artifacts.zip` from your Google Drive (`MyDrive/CareerLens_AI/careerlens_artifacts.zip`).
7. Extract the ZIP contents directly into `backend/artifacts/` so `backend/artifacts/manifest.json` is present.
8. Restart the FastAPI backend and verify `GET /ready` returns `"artifacts_loaded": true, "manifest_verified": true`.
