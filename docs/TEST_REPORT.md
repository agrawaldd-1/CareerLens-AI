# CareerLens AI — Automated Test Report

## 1. Standard Backend `pytest` Suite
- **Command:** `.\.venv\Scripts\pytest.exe -v` (from `backend/`)
- **Result:** **`21 passed, 1 skipped, 0 failed`** (`test_live_mongodb_full_lifecycle_and_isolation` is opt-in and skipped unless `RUN_LIVE_MONGODB_TESTS=1`).

## 2. Opt-In Live MongoDB Atlas Integration Test
- **Command:** `RUN_LIVE_MONGODB_TESTS=1 .\.venv\Scripts\pytest.exe tests/test_live_mongodb.py -v`
- **Result:** **`1 passed, 0 failed`** (duration: 14.04s).

## 3. Full-Artifact Inference Parity (`scripts/verify_inference_parity.py`)
- **Command:** `.\backend\.venv\Scripts\python.exe scripts\verify_inference_parity.py --artifacts-dir backend/artifacts`
- **Result:** **`24/24 matched`** (3 synthetic probes × 8 selectors: `logreg`, `svm`, `ann`, `rnn`, `lstm`, `bilstm`, `distilbert`, `champion`).

## 4. Browser E2E Verification
- **Target:** `http://127.0.0.1:5173` + `http://127.0.0.1:8000` (live MongoDB Atlas)
- **Result:** **8/8 steps passed** (Landing, Model Lab, Register, Job Create, DOCX Upload + Classification + Low-Confidence Warning, Compatibility Analysis, History Reload + Re-Login Persistence, Delete).

## 5. Frontend `Vitest`, `ESLint`, Build & Static Checks
- **Vitest (`npm.cmd test`):** **`3 passed, 0 failed`**
- **ESLint (`npm.cmd run lint`):** **`0 errors`** (59 unused-import warnings)
- **Vite Production Build (`npm.cmd run build`):** Succeeded
- **Notebook AST Check:** `AST OK for 20 notebook code cells`
- **Backend `compileall` & `git diff --check`:** Exited `0`
