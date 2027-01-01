# CareerLens AI — Automated Test Report

> **Scope Note:** Backend API tests used an async in-memory MongoDB test double (`FakeDatabase` in `backend/tests/conftest.py`) because live MongoDB Atlas credentials are not present in this environment. Trained Colab model inference was tested for strict `503` unavailability and SHA-256 tamper rejection; full trained-model parity awaits Colab execution.

## 1. Backend `pytest` Suite
- **Command:** `.\.venv\Scripts\pytest.exe -v`
- **Result:** **11 passed, 0 failed** (duration: 2.16s)
- **Tests Verified:**
  - `test_api.py::test_health_and_ready` — PASSED
  - `test_api.py::test_auth_and_cross_user_isolation` — PASSED
  - `test_api.py::test_file_signature_validation_rejects_fake_pdf` — PASSED
  - `test_api.py::test_end_to_end_job_analysis_and_deletion` — PASSED
  - `test_api.py::test_untrained_classify_returns_503` — PASSED
  - `test_ml.py::test_preprocessing_preserves_technical_tokens` — PASSED
  - `test_ml.py::test_transformer_preprocessing_redacts_pii` — PASSED
  - `test_ml.py::test_skill_alias_normalization` — PASSED
  - `test_ml.py::test_related_skills_not_treated_as_exact_match` — PASSED
  - `test_ml.py::test_hybrid_entity_extraction` — PASSED
  - `test_ml.py::test_artifact_manager_rejects_checksum_tampering` — PASSED

## 2. Frontend `Vitest` Suite
- **Command:** `npm.cmd test`
- **Result:** **3 passed, 0 failed** (duration: 2.98s)
- **Tests Verified:**
  - `LandingPage` renders title & ethical disclaimer — PASSED
  - `LoginPage` renders email/password form — PASSED
  - `ModelLabPage` renders architecture cards & honest `NOT YET LOADED` status — PASSED

## 3. Frontend Lint & Production Build
- **ESLint (`npm.cmd run lint`):** 0 errors (59 unused-import warnings)
- **Vite Production Build (`npm.cmd run build`):** Succeeded in 8.20s (`dist/index.html` + CSS + JS bundle)
