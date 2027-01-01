# CareerLens AI — Final Integration & Acceptance Report

## 1. Full-Training Dataset Counts (Observed in Executed Colab Notebook)
- **Original resumes:** 2,484
- **Exact duplicates removed:** 2
- **Empty resumes removed:** 1
- **Cleaned resumes:** 2,481 (24 categories)
- **Splits:** Training = 1,771 | Validation = 356 | Testing = 354

## 2. Installed Full-Training Artifact Bundle
- **Source ZIP:** `C:\Users\DELL\Downloads\careerlens_artifacts.zip` (`284,159,203` bytes, SHA-256: `596360b8a8fc7a0c90aef71d8e214f2cdfb89c9d87bac297c5e6a695887916a6`)
- **Installed Location:** `backend/artifacts/` (`backend/artifacts_smoke/` preserved separately)
- **Manifest:** `schema_version = 2`, `model_version = "1.1.0"`, `training_status = "COMPLETED"`, `19/19` SHA-256 checksums verified.

## 3. Live MongoDB Atlas, Parity & Browser E2E
- **MongoDB Atlas (`careerlens_ai`):** Live ping, 7 collections, and indexes verified; opt-in `test_live_mongodb.py` passed.
- **Inference Parity (`verify_inference_parity.py --artifacts-dir backend/artifacts`):** **`24/24 matched`**.
- **Browser E2E (`http://127.0.0.1:5173`):** All 8 workflow steps verified with zero console/API errors.
- **Measured Peak CPU RAM:** `1,110.3 MB` RSS (`DistilBERT + SBERT MPNet`); requires ≥ `2 GB RAM` for full production serving.
