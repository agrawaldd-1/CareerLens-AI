# CareerLens AI — Pre-Training Audit & Hardening Report

## Scope & Baseline
- **Initial Audit Baseline:** `1b24352271cac958ab48e9c23629b8b589253592` (`main`)
- **Final Hardening Baseline:** `cd3932fe1099f61726815e0d20332239fcdac0a9` (`main`)
- **Smoke Verification Baseline:** `0b093d380cf6a2d6324b38ff5733b97e9f032ebe` (`main`)
- **Model Status:** `SMOKE_VERIFIED` (smoke artifacts verified in `backend/artifacts_smoke/`; full training not yet executed)

## Audit & Hardening Corrections Implemented

1. **Artifact Manager Hardening (`backend/app/ml/artifact_manager.py`):**
   - Rejects missing or unknown `champion_models["classification"]` IDs and invalid `training_status` values (only `COMPLETED` and `SMOKE_TEST` allowed).
   - Never sets `artifacts_loaded=True` unless the champion classifier has been successfully loaded.
   - Distinguishes smoke-test artifacts (`is_smoke_artifact=True`) from full artifacts.
   - Validates classifier IDs against expected types, `ordered_classes` vs `classes.json` / `label_encoder.classes_`, `vocab.json` (`<PAD>`=0, `<UNK>`=1), architecture dimensions, DistilBERT required model/tokenizer files (`local_files_only=True`), and probability output shapes/finiteness.
   - Converts unavailable inference or model-loading failures into controlled `RuntimeError` exceptions for HTTP `503`.

2. **SBERT & Skill Matching Hardening (`backend/app/ml/semantic_matcher.py`):**
   - Resolves the verified SBERT champion from `matching_config.json` and cross-checks against `manifest.json`; resets stale model and embedding cache on model switch.
   - Preserves `LOAD_PRETRAINED_SBERT` configuration (`false` by default → `tfidf-cosine-fallback`).
   - Counts only exact matches and verified aliases in `matched_skills` and `skill_coverage_percent`; semantic-only evidence (`>= 0.65`) is placed in `related_skills` (`related_unverified`).

3. **FastAPI Readiness & Model Dispatch (`backend/app/routes/system.py`, `models.py`):**
   - `/ready` explicitly separates `database_ready`, `application_ready`, and `model_ready`, plus `is_smoke_artifact`.
   - `/api/models/classify` supports `champion`, `logreg`, `svm`, `ann`, `rnn`, `lstm`, `bilstm`, `distilbert` (HTTP `422` for invalid selectors, HTTP `503` when unavailable).

4. **Notebook Privacy, Reproducibility & Parity (`notebooks/CareerLens_AI.ipynb`, `scripts/verify_inference_parity.py`):**
   - Replaced real validation excerpts in `parity_probes.json` with fictional synthetic resume texts.
   - Records exact versions of Python, NumPy, scikit-learn, joblib, scipy, PyTorch, transformers, sentence-transformers, gensim, and datasets in `manifest.json`.
   - Clarifies that grouped splitting reduces leakage risk without guaranteeing complete elimination, and that resume-specific NER training has not occurred.
   - `scripts/verify_inference_parity.py` resolves one canonical absolute `backend/artifacts` path, rejects empty probes, and requires coverage of all exported classifiers plus `champion`.
