# CareerLens AI — Full Training Report

> **Important:** STSB Pearson/Spearman correlations measure general semantic textual similarity, not domain-specific Resume–JD matching accuracy. Compatibility scores are heuristic document relevance indicators, not hiring probabilities.

## 1. Training Configuration & Dataset
- **Notebook:** `notebooks/CareerLens_AI.ipynb` (`LIGHTWEIGHT_MODE = False`, `SEED = 42`, Tesla T4 GPU)
- **Dataset:** `snehaanbhawal/resume-dataset` (SHA-256: `816a7cd985a9a41e3ce8d1e83cb7e1beb1e854a89c1cf1fd0d75494faaa0559d`, 24 categories)
- **Filtering & Split Changes (Smoke vs. Full):** Full run incorporated the automated post-preprocessing empty-resume removal and SQLite-backed MLflow tracking (`CareerLens_AI_Full`), with full-mode sequence length `384`, DistilBERT max length `512`, ANN up to `20` epochs, RNN/LSTM/BiLSTM `14` epochs, and DistilBERT `4` epochs.

## 2. Architecture Contract (Verified)
- **ANN:** `8000` TF-IDF features → `512` → `256` → `24` classes (`dropout=0.35`)
- **RNN / LSTM / BiLSTM:** `vocab_size=12000`, `embed_dim=100`, `hidden_dim=128`, `max_seq_len=384`, `24` classes (`dropout=0.35`)
- **DistilBERT:** `6` layers, `12` heads, `hidden_dim=768`, `vocab=30522`, `max_length=512`, `24` classes (`104` safetensors tensors)

## 3. Classification Validation Results (`metrics_summary.json`)
| ID | Model | Val Accuracy | Val Macro F1 | Val Weighted F1 | Train Time (s) | Latency (ms/sample) | Size (MB) |
|---|---|---:|---:|---:|---:|---:|---:|
| `distilbert` | DistilBERT (fine-tuned) | 0.8371 | 0.7555 | 0.8214 | 165.627 | 19.9745 | 268.614 |
| `svm` | TF-IDF + Calibrated LinearSVM | 0.6461 | 0.5801 | 0.6318 | — | — | — |
| `ann` | PyTorch ANN | 0.5534 | 0.5253 | 0.5535 | — | — | — |
| `logreg` | TF-IDF + LogisticRegression | 0.5871 | 0.5250 | 0.5649 | — | — | — |
| `lstm` | LSTM | 0.5787 | 0.4886 | 0.5364 | — | — | — |
| `bilstm` | Bidirectional LSTM | 0.5337 | 0.4816 | 0.5191 | — | — | — |
| `rnn` | Vanilla RNN | 0.4242 | 0.3535 | 0.3896 | — | — | — |

- **Selected Classification Champion:** `distilbert` (Val Macro Precision: `0.7681`, Val Macro Recall: `0.7678`)
- **Held-Out Test Results (`distilbert`):** Accuracy = `0.8390`, Macro F1 = `0.7742`, Weighted F1 = `0.8237`
- *Note:* Held-out test split is from the same `snehaanbhawal/resume-dataset` distribution, not an independent external benchmark.

## 4. SBERT Semantic Matching Results (STSB)
- `sentence-transformers/all-mpnet-base-v2`: Val Pearson = `0.8806`, Val Spearman = `0.8810`, Latency = `1.613` ms/text (**Selected Semantic Champion**)
- `sentence-transformers/all-MiniLM-L6-v2`: Val Pearson = `0.8696`, Val Spearman = `0.8671`, Latency = `0.314` ms/text
- **Held-Out STSB Test (`all-mpnet-base-v2`):** Pearson = `0.8404`, Spearman = `0.8342` (pretrained SBERT; not domain fine-tuned)

## 5. Smoke vs. Full Training Comparison
- DistilBERT Val Macro F1 improved from `0.6650` (smoke, 2 epochs, `max_len=256`) to `0.7555` (full, 4 epochs, `max_len=512`), and held-out test Macro F1 improved from `0.6498` to `0.7742`.

## 6. Low-Confidence Behavior & Known Limitations
- Synthetic probe predictions with `distilbert`: AI/ML developer → `INFORMATION-TECHNOLOGY` (`0.1781`), React frontend developer → `INFORMATION-TECHNOLOGY` (`0.1708`), Financial accountant → `BANKING` (`0.1410`). All three trigger `low_confidence_warning = True` (`< 0.35`), surfacing alternative top predictions without claiming calibrated certainty.
- No resume-specific NER model was trained (`deterministic_skill_dictionary_and_regex(no_trained_ner)`).
- Models are not bias-free or universally accurate across unseen resume formats.
