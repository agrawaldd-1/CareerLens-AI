# CareerLens AI — Automated Test Report

## 1. Full Profile Backend `pytest` (`backend/.venv`)
- **Command:** `.\backend\.venv\Scripts\python.exe -m pytest backend\tests -q`
- **Result:** **`23 passed, 3 skipped, 0 failed`** (`42.35s`)
- **Skipped:** `test_live_mongodb_full_lifecycle_and_isolation` (opt-in `RUN_LIVE_MONGODB_TESTS=1`), `test_lightweight_onnx_profile_and_parity` & `test_lightweight_profile_api_endpoints_and_503_for_unavailable` (`onnxruntime` is isolated to `.venv_lightweight`).

## 2. Lightweight Profile Backend `pytest` (`backend/.venv_lightweight`, zero `torch`/`transformers`)
- **Command:** `.\backend\.venv_lightweight\Scripts\python.exe -m pytest backend\tests -q`
- **Result:** **`22 passed, 4 skipped, 0 failed`** (`6.48s`)
- **Verified:** `test_lightweight_onnx_profile_and_parity` (`v1.3.0-lightweight`, `uint8`, `distilbert-onnx-uint8-standard`), `test_lightweight_profile_api_endpoints_and_503_for_unavailable`, and `test_rejects_gather_int8_variant`.
- **Skipped:** `test_live_mongodb_full_lifecycle_and_isolation` (opt-in) and 3 PyTorch/HF tests (`torch`/`transformers` intentionally absent).

## 3. Live MongoDB Atlas Integration (`RUN_LIVE_MONGODB_TESTS=1`)
- **Command (from `backend/`):** `$env:RUN_LIVE_MONGODB_TESTS="1"; .\.venv\Scripts\python.exe -m pytest tests\test_live_mongodb.py -q`
- **Result:** **`1 passed, 0 failed`** (`28.87s`) — verified real Atlas registration, login, resume upload/classification, JD creation, analysis persistence, cross-user isolation, and test record cleanup.

## 4. Inference Parity (`scripts/verify_inference_parity.py`)
- **Full Profile (`backend/artifacts`):** **`24/24 matched`**
- **Lightweight UINT8 Profile (`backend/artifacts_lightweight`, `--profile lightweight`):** **`6/6 matched`**

## 5. Frontend `Vitest`, `ESLint`, Build & Static Checks
- **Vitest (`npm.cmd test -- --run`):** **`3 passed, 0 failed`** (`15.35s`)
- **ESLint (`npm.cmd run lint`):** **`0 errors`** (`59` unused-import warnings)
- **Vite Production Build (`npm.cmd run build`):** Succeeded (`12.11s`)
- **Notebook AST Check:** `Notebook AST OK`
- **Backend `compileall`:** Exited `0`
