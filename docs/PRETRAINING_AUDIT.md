# CareerLens AI — Pre-Training Audit Report

## Scope & Baseline
- **Baseline Commit:** `1b24352271cac958ab48e9c23629b8b589253592` (`main`)
- **Model Status:** `NOT_TRAINED` (awaiting manual Google Colab execution)

## Audit Findings & Corrections Implemented

1. **Leakage-Free Splitting & Near-Duplicate Grouping (`notebooks/CareerLens_AI.ipynb`):**
   - Added character n-gram TF-IDF (`char_wb`, 3–5) cosine similarity `>= 0.95` + repeated `ID` Union-Find grouping prior to splitting.
   - Switched to `StratifiedGroupKFold` for 70/15/15 splits with explicit assertions verifying zero group overlap and full class coverage across splits.
   - Clarified that regex contact/URL redaction is not complete anonymization.

2. **Classifier Pipeline & Packed Recurrent Models (`notebooks/CareerLens_AI.ipynb`, `backend/app/ml/classifiers.py`):**
   - Added calibrated SVM (`CalibratedClassifierCV(LinearSVC)` -> `svm`), `ResumeANN` (`ann`), packed `SequenceClassifier` (`rnn`, `lstm`, `bilstm` using `pack_padded_sequence` / `pad_packed_sequence` so backward LSTM states never process `<PAD>`), and fine-tuned `distilbert-base-uncased` (`distilbert`).
   - Replaced hardcoded DistilBERT test evaluation with dynamic champion evaluation based on validation macro F1.
   - Separated STSB validation selection (Spearman) from held-out STSB test evaluation.

3. **Artifact Contract v2 (`model_version = "1.1.0"`, `schema_version = 2`):**
   - Fresh export directories prevent stale artifacts.
   - Separate smoke (`careerlens_artifacts_smoke.zip`) and full (`careerlens_artifacts.zip`) ZIP exports.
   - Exports `parity_probes.json`, `classes.json`, `architecture_config.json`, `metrics_summary.json`, and `manifest.json` with SHA-256 checksums for all files.

4. **Backend Artifact Manager & FastAPI Dispatch (`backend/app/ml/artifact_manager.py`, `routes/models.py`, `routes/system.py`):**
   - Enforces `schema_version == 2`, required fields, path-traversal protection, unlisted-file rejection, class-mapping verification, and stale state reset on failure.
   - Startup-loads only the champion classifier; lazy-loads alternative classifiers on demand (`cpu`, `weights_only=True`, `local_files_only=True` for DistilBERT).
   - Supports selectors `champion`, `logreg`, `svm`, `ann`, `rnn`, `lstm`, `bilstm`, `distilbert` (HTTP `422` for invalid selectors, HTTP `503` when unavailable; never silently falls back to `logreg`).

5. **Frontend (`frontend/src/pages/ModelLabPage.jsx`) & Parity Tooling (`scripts/verify_inference_parity.py`):**
   - Displays `NOT_TRAINED` status, active semantic model, available classifiers, selected champion, and held-out champion test metrics when loaded.
   - Added `scripts/verify_inference_parity.py` to compare notebook probe predictions against backend inference.
