# CareerLens AI — Automated Test Report

## 1. Full Profile Backend `pytest` (`backend/.venv`)
- **Command:** `.\.venv\Scripts\pytest.exe -v`
- **Result:** **`22 passed, 3 skipped, 0 failed`** (`22.25s`)
- **Skipped:** `test_live_mongodb_full_lifecycle_and_isolation` (opt-in `RUN_LIVE_MONGODB_TESTS=1`), `test_lightweight_onnx_profile_and_parity` & `test_lightweight_profile_api_endpoints_and_503_for_unavailable` (`onnxruntime` is isolated to `.venv_lightweight`).

## 2. Lightweight Profile Backend `pytest` (`backend/.venv_lightweight`, zero `torch`/`transformers`)
- **Command:** `.\.venv_lightweight\Scripts\pytest.exe tests/test_ml.py tests/test_api.py -v -k "lightweight or provision or preprocessing or skill or hybrid or health or auth or signature or job"`
- **Result:** **`12 passed, 12 deselected, 0 failed`** (`5.42s`)

## 3. Inference Parity (`scripts/verify_inference_parity.py`)
- **Full Profile (`backend/artifacts`):** **`24/24 matched`**
- **Lightweight Profile (`backend/artifacts_lightweight`):** **`6/6 matched`**

## 4. Frontend `Vitest`, `ESLint`, Build & Static Checks
- **Vitest (`npm.cmd test`):** **`3 passed, 0 failed`** (`3.29s`)
- **ESLint (`npm.cmd run lint`):** **`0 errors`** (`59` unused-import warnings)
- **Vite Production Build (`npm.cmd run build`):** Succeeded (`7.67s`)
- **Notebook AST Check:** `AST OK for 21 notebook code cells`
- **Backend `compileall` & `git diff --check`:** Exited `0`
