# CareerLens AI — Automated Test Report

> **Scope Note:** Backend API tests used an async in-memory MongoDB test double (`FakeDatabase` in `backend/tests/conftest.py`). Local backend environment has `torch-2.16.0+cpu`, `transformers-5.27.1`, and `scikit-learn-1.6.1` aligned with the Colab smoke export.

## 1. Smoke Artifact Inference Parity (`scripts/verify_inference_parity.py`)
- **Command:** `.\backend\.venv\Scripts\python.exe scripts\verify_inference_parity.py --artifacts-dir backend/artifacts_smoke`
- **Result:** **`24/24 matched`** (3 synthetic probes × 8 selectors: `logreg`, `svm`, `ann`, `rnn`, `lstm`, `bilstm`, `distilbert`, `champion`) with zero `InconsistentVersionWarning`.

## 2. Notebook & Backend Compilation
- **Notebook AST Check:** `AST OK for 15 notebook code cells` (`notebooks/CareerLens_AI.ipynb`)
- **Backend & Parity Script Compile:** `compileall` exited with code `0`
- **Git Whitespace Check (`git diff --check`):** Exited with code `0`

## 3. Backend `pytest` Suite
- **Command:** `.\.venv\Scripts\pytest.exe -v`
- **Result:** **`20 passed, 0 skipped, 0 failed`** (duration: 19.91s)
- Includes `test_smoke_artifacts_api_endpoints_and_dispatch` verifying `/ready`, `/api/models`, `/api/models/metrics`, and `/api/models/classify` against `backend/artifacts_smoke/`.

## 4. Frontend `Vitest`, `ESLint`, and Production Build
- **Vitest (`npm.cmd test`):** **`3 passed, 0 failed`** (duration: 2.22s)
- **ESLint (`npm.cmd run lint`):** **`0 errors`** (59 unused-import warnings)
- **Vite Production Build (`npm.cmd run build`):** Succeeded in 9.40s
