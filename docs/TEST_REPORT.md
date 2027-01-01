# CareerLens AI — Automated Test Report

## 1. Full Profile Backend `pytest` (`backend/.venv`)
- **Command:** `.\.venv\Scripts\pytest.exe -v`
- **Result:** **`21 passed, 3 skipped, 0 failed`** (`24.17s`)
- **Skipped:** `test_live_mongodb_full_lifecycle_and_isolation` (opt-in `RUN_LIVE_MONGODB_TESTS=1`), `test_lightweight_onnx_profile_and_parity` & `test_lightweight_profile_api_endpoints_and_503_for_unavailable` (`onnxruntime` is isolated to `.venv_lightweight`).

## 2. Lightweight Profile Backend `pytest` (`backend/.venv_lightweight`, zero `torch`/`transformers`)
- **Command:** `.\.venv_lightweight\Scripts\pytest.exe tests/test_ml.py tests/test_api.py -v -k "lightweight or preprocessing or skill or hybrid or health or auth or signature or job"`
- **Result:** **`11 passed, 12 deselected, 0 failed`** (`7.51s`)

## 3. Full-Artifact Inference Parity (`scripts/verify_inference_parity.py`)
- **Command:** `.\backend\.venv\Scripts\python.exe scripts\verify_inference_parity.py --artifacts-dir backend/artifacts`
- **Result:** **`24/24 matched`**

## 4. Frontend `Vitest`, `ESLint`, Build & Static Checks
- **Vitest (`npm.cmd test`):** **`3 passed, 0 failed`** (`6.51s`)
- **ESLint (`npm.cmd run lint`):** **`0 errors`** (`59` unused-import warnings)
- **Vite Production Build (`npm.cmd run build`):** Succeeded (`10.23s`)
- **Notebook AST Check:** `AST OK for 21 notebook code cells`
- **Backend `compileall` & `git diff --check`:** Exited `0`
