# CareerLens AI — Smoke Training & Artifact Verification Report

> **Important:** The metrics below are from a **smoke run (`LIGHTWEIGHT_MODE = True`, `training_status = SMOKE_TEST`)** for pipeline and artifact contract verification. They are **not** final full-training results and **not** domain-specific Resume–JD matching accuracy.

## 1. Colab Execution Environment
- **Python:** `3.13.18` | **GPU:** `Tesla T4` (`cuda`) | **Seed:** `42`
- **PyTorch:** `2.14.1+cu130` | **Transformers:** `5.24.1` | **Sentence-Transformers:** `5.7.0`
- **NumPy:** `2.4.6` | **Scikit-learn:** `1.6.1` | **Joblib:** `1.6.0` | **SciPy:** `1.16.3`
- **Gensim:** `4.4.0` | **Datasets:** `5.0.1` | **MLflow:** `3.19.0` (SQLite backend)

## 2. Dataset Statistics (Observed in Colab)
- **Original resumes:** 2,484 | **Exact duplicates removed:** 2 | **Near-duplicate links (`>=0.95`):** 17
- **Unique groups before empty-resume removal:** 2,466 | **Categories:** 24
- **Empty training resumes removed:** 1 (now automated in `CareerLens_AI.ipynb` prior to splitting)
- **Splits:** Train = 1,778 | Val = 351 | Test = 352 (all group overlap checks = 0)
- **STSB:** Train = 5,749 | Val = 1,500 | Test = 1,379 (smoke evaluated on up to 300 pairs each)

## 3. Smoke Classification Results (`metrics_summary.json`)
| ID | Model | Val Accuracy | Val Macro F1 | Val Weighted F1 | Size (MB) |
|---|---|---:|---:|---:|---:|
| `distilbert` | DistilBERT (fine-tuned) | 0.7664 | 0.6650 | 0.7182 | 268.614 |
| `svm` | TF-IDF + Calibrated LinearSVM | 0.6980 | 0.6501 | 0.6849 | 4.616 |
| `logreg` | TF-IDF + LogisticRegression | 0.6752 | 0.6444 | 0.6619 | 1.537 |
| `ann` | PyTorch ANN | 0.5726 | 0.5448 | 0.5782 | 16.939 |
| `bilstm` | Bidirectional LSTM | 0.4217 | 0.3262 | 0.3564 | 5.770 |
| `lstm` | LSTM | 0.4274 | 0.3217 | 0.3460 | 5.286 |
| `rnn` | Vanilla RNN | 0.2906 | 0.2106 | 0.2299 | 4.933 |

- **Smoke Classification Champion:** `distilbert`
- **Held-Out Champion Test Metrics:** Accuracy = `0.7500`, Macro F1 = `0.6498`, Weighted F1 = `0.7109`

## 4. Smoke Semantic Matching Results (STSB)
- `sentence-transformers/all-MiniLM-L6-v2`: Val Pearson = `0.9271`, Val Spearman = `0.9333`
- `sentence-transformers/all-mpnet-base-v2`: Val Pearson = `0.9357`, Val Spearman = `0.9356` (**Selected Semantic Champion**)
- **STSB Held-Out Test (`all-mpnet-base-v2`):** Pearson = `0.9395`, Spearman = `0.9418`

## 5. Smoke Artifact Verification & Parity
- **ZIP File:** `careerlens_artifacts_smoke.zip` (284,144,432 bytes)
- **ZIP SHA-256:** `99b4e0d0aa96d0ded00e711dbf26caccaefe404a24532b7e0ae380c92ecaa389`
- **Verified Manifest:** `schema_version: 2`, `model_version: 1.1.0`, `training_status: SMOKE_TEST`, `19` artifact SHA-256 checksums verified.
- **Inference Parity (`backend/artifacts_smoke`):** **24/24 checks matched** across 3 synthetic probes × 8 selectors (`logreg`, `svm`, `ann`, `rnn`, `lstm`, `bilstm`, `distilbert`, `champion`).

## 6. Permanent Corrections Applied After Smoke Run
1. **Empty Resume Filter (`CareerLens_AI.ipynb`):** Automated post-preprocessing removal of empty/unusable resumes before splitting, with non-empty assertions on all splits.
2. **MLflow SQLite Backend (`CareerLens_AI.ipynb`):** Migrated from deprecated `file://` to `sqlite:////content/careerlens_mlflow.db` with separate `CareerLens_AI_Smoke` / `CareerLens_AI_Full` experiments and `sqlite3.backup` to Google Drive.
3. **NER Metadata Accuracy:** Corrected metadata to `deterministic_skill_dictionary_and_regex(no_trained_ner)` (no trained NER model exists).

## 7. Next Full-Training Instructions
1. Open `notebooks/CareerLens_AI.ipynb` in Google Colab (T4 GPU).
2. Set `LIGHTWEIGHT_MODE = False` in Cell 2 (uses full-mode config: ANN 20 epochs, RNN/LSTM/BiLSTM 14 epochs, `MAX_SEQ_LEN=384`, DistilBERT 4 epochs, `MAX_BERT_LEN=512`).
3. Run **Runtime → Run all** to generate `careerlens_artifacts.zip` and `careerlens_mlflow_full.db` in Google Drive.
4. Extract `careerlens_artifacts.zip` into `backend/artifacts/` and run `.\backend\.venv\Scripts\python.exe scripts\verify_inference_parity.py`.
