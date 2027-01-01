# CareerLens AI — Model Evaluation Methodology

> **Policy:** No fabricated metrics are included. Actual metrics are recorded by `notebooks/CareerLens_AI.ipynb` into `metrics_summary.json` and MLflow during Colab execution.

## Task-Separated Evaluation
Unrelated tasks are never combined into a single leaderboard:

### 1. Resume Classification (24 Categories)
- **Metrics:** Accuracy, Macro Precision, Macro Recall, Macro F1, Weighted F1, Confusion Matrix, Training Time, Inference Latency (ms/sample), Checkpoint Size (MB).
- **Model Selection:** Champion is selected on the **validation** split; the **test** split is evaluated once after selection.

### 2. General Semantic Similarity (`sentence-transformers/stsb`)
- **Metrics:** Pearson correlation, Spearman rank correlation, encoding latency.

### 3. Resume–JD Ranking Benchmark (`scripts/resume_jd_benchmark.json`)
- **Metrics:** Precision@K, Recall@K, MRR, NDCG@K against the 0–3 relevance rubric.

### 4. Entity Extraction
- **Comparison:** Deterministic skill dictionary baseline vs. Hybrid Transformer NER (`dslim/bert-base-NER`).
