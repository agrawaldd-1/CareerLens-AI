# CareerLens AI — Automated Test Report

> **Scope Note:** Backend API tests used an async in-memory MongoDB test double (`FakeDatabase` in `backend/tests/conftest.py`). CPU PyTorch (`torch-2.16.0+cpu`) is installed in `backend/.venv`, so all neural architecture tests executed with zero skipped tests. Model status remains `NOT_TRAINED` until Colab artifacts are exported.

## 1. Notebook & Backend Compilation
- **Notebook AST Check:** `AST OK for 15 notebook code cells` (`notebooks/CareerLens_AI.ipynb`)
- **Backend & Parity Script Compile:** `compileall` exited with code `0`
- **Git Whitespace Check (`git diff --check`):** Exited with code `0`

## 2. Backend `pytest` Suite
- **Command:** `.\.venv\Scripts\pytest.exe -v`
- **Result:** **19 passed, 0 skipped, 0 failed** (duration: 4.10s)
- **Key Hardening Coverage:**
  - `test_artifact_manager_rejects_missing_champion_and_invalid_training_status`
  - `test_artifact_manager_rejects_old_schema_and_resets_stale_state`
  - `test_artifact_manager_rejects_checksum_tampering_and_unlisted_files`
  - `test_artifact_manager_rejects_unsafe_paths`
  - `test_artifact_manager_classifier_dispatch_and_invalid_selector`
  - `test_sbert_champion_selection_and_cache_reset`
  - `test_related_skills_and_semantic_only_not_counted_as_verified`
  - `test_parity_script_directory_resolution_and_validation`
  - `test_pytorch_ann_and_packed_sequence_architectures`

## 3. Frontend `Vitest`, `ESLint`, and Production Build
- **Vitest (`npm.cmd test`):** **3 passed, 0 failed** (duration: 3.84s)
- **ESLint (`npm.cmd run lint`):** **0 errors** (59 unused-import warnings)
- **Vite Production Build (`npm.cmd run build`):** Succeeded in 8.97s
