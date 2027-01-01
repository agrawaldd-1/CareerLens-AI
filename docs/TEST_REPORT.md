# CareerLens AI — Automated Test Report

> **Scope Note:** Backend API tests used an async in-memory MongoDB test double (`FakeDatabase` in `backend/tests/conftest.py`). `test_pytorch_ann_and_packed_sequence_architectures` was skipped locally because `torch` is not installed in the lightweight `backend/.venv`. Model status remains `NOT_TRAINED` until Colab artifacts are exported.

## 1. Notebook & Backend Compilation
- **Notebook AST Check:** `AST OK for 15 notebook code cells` (`notebooks/CareerLens_AI.ipynb`)
- **Backend & Parity Script Compile:** `compileall` exited with code `0`

## 2. Backend `pytest` Suite
- **Command:** `.\.venv\Scripts\pytest.exe -v`
- **Result:** **15 passed, 1 skipped, 0 failed** (duration: 8.50s)
- **Skipped:** `tests/test_ml.py::test_pytorch_ann_and_packed_sequence_architectures` (`torch` not installed in local `.venv`)

## 3. Frontend `Vitest`, `ESLint`, and Production Build
- **Vitest (`npm.cmd test`):** **3 passed, 0 failed**
- **ESLint (`npm.cmd run lint`):** **0 errors** (59 unused-import warnings)
- **Vite Production Build (`npm.cmd run build`):** Succeeded
