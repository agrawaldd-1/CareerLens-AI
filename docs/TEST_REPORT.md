# CareerLens AI — Automated Test Report

> **Scope Note:** Backend API tests used an async in-memory MongoDB test double (`FakeDatabase` in `backend/tests/conftest.py`) because live MongoDB Atlas credentials and a local `mongod` instance are not present in this environment. Local `backend/.venv` has `torch-2.16.0+cpu`, `transformers-5.27.1`, `sentence-transformers`, and `scikit-learn-1.6.1`.

## 1. Full-Artifact Inference Parity (`scripts/verify_inference_parity.py`)
- **Command:** `.\backend\.venv\Scripts\python.exe scripts\verify_inference_parity.py --artifacts-dir backend/artifacts`
- **Result:** **`24/24 matched`** (3 synthetic probes × 8 selectors: `logreg`, `svm`, `ann`, `rnn`, `lstm`, `bilstm`, `distilbert`, `champion`).

## 2. SBERT Champion & Fallback Verification
- **`LOAD_PRETRAINED_SBERT=true`:** Loaded `sentence-transformers/all-mpnet-base-v2` (199 weights, 768-dim embeddings, token-aware chunking = 3 chunks, cosine similarity verified).
- **`LOAD_PRETRAINED_SBERT=false`:** Cleanly falls back to `tfidf-cosine-fallback` and clears embedding cache.

## 3. Notebook & Backend Compilation
- **Notebook AST Check:** `AST OK for 20 notebook code cells` (`notebooks/CareerLens_AI.ipynb`)
- **Backend & Parity Script Compile:** `compileall` exited with code `0`

## 4. Backend `pytest` Suite
- **Command:** `.\.venv\Scripts\pytest.exe -v`
- **Result:** **`21 passed, 0 skipped, 0 failed`** (duration: 15.66s)
- Includes `test_full_artifacts_e2e_and_low_confidence` verifying `/ready`, `/api/models`, low-confidence warnings on all 3 synthetic probes, and the full Resume → Job → Analyze → History → Delete workflow.

## 5. Frontend `Vitest`, `ESLint`, and Production Build
- **Vitest (`npm.cmd test`):** **`3 passed, 0 failed`** (duration: 2.44s)
- **ESLint (`npm.cmd run lint`):** **`0 errors`** (59 unused-import warnings)
- **Vite Production Build (`npm.cmd run build`):** Succeeded in 5.55s
