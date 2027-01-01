# CareerLens AI — AI/ML Interview Preparation Guide

## Core Concepts Mapped to Implementation
1. **ANN, Activations, Loss, Backprop & Regularization:** Implemented in `ResumeANN` (`Linear → ReLU → Dropout → Linear → ReLU → Dropout → Output`) with `CrossEntropyLoss` (class-weighted), Adam, `ReduceLROnPlateau`, and early stopping.
2. **TF-IDF vs. Word2Vec vs. Contextual Embeddings:** TF-IDF captures sparse n-gram importance (fit on train only); Word2Vec learns dense 100d static embeddings; DistilBERT produces contextualized token representations via self-attention.
3. **RNN, LSTM, BiLSTM & Vanishing Gradients:** Vanilla RNN suffers from vanishing gradients over long resumes. LSTM introduces Forget, Input, and Output gates plus a Cell State; BiLSTM reads forward and backward, using masked mean pooling and gradient clipping (`max_norm=1.0`).
4. **Transformers, Self-Attention & DistilBERT:** Self-attention computes $\text{softmax}(\frac{QK^T}{\sqrt{d_k}})V$ across multi-head subspaces. DistilBERT retains 6 Transformer encoder layers via knowledge distillation, fine-tuned with `AdamW`, linear warmup, and mixed precision.
5. **Sentence-BERT & Contrastive Learning:** Siamese bi-encoder architecture with mean pooling and L2 normalization enables fast cosine similarity between resume sections and JDs.
6. **Data Leakage Prevention:** Exact deduplication happens before stratified 70/15/15 splitting; TF-IDF, Word2Vec, vocabularies, and `LabelEncoder` are fit exclusively on the training split.
7. **Evaluation & Ranking Metrics:** Classification uses Macro/Weighted F1 (due to class imbalance); STSB uses Pearson/Spearman; Resume–JD ranking uses Precision@K, Recall@K, MRR, and NDCG@K.

## Sample Project-Specific Q&A
- **Q: Why not use DistilBERT blindly as the champion?**
  *A: We benchmarked TF-IDF baselines, ANN, RNN, LSTM, BiLSTM, and DistilBERT on the same validation split and compare macro F1 against inference latency and memory footprint (critical for 512 MB free hosting).*
- **Q: Why separate `related_unverified` skills from `exact_match`?**
  *A: Knowing React does not prove proficiency in Angular. Treating them as interchangeable causes false-positive skill matches.*

## Resume Bullet Points (Grounded in Implemented Work)
- Built **CareerLens AI**, a full-stack NLP & Deep Learning resume intelligence platform using **PyTorch** (ANN, RNN, LSTM, BiLSTM), **DistilBERT**, **Sentence-BERT**, **FastAPI**, **PyMongo Async (MongoDB Atlas)**, and **React + Tailwind CSS**.
- Designed a leakage-free 27-section **Google Colab** training pipeline with **MLflow** experiment tracking, **SHA-256** artifact manifest verification, and **tokenizer-aware** semantic chunking.
- Engineered a **4-tier skill gap analyzer** (exact, semantic, related-unverified, missing) and **magic-byte validated** PDF/DOCX parser with JWT authentication and automated `pytest` + `Vitest` test suites.
