# CareerLens AI — Model Training Guide

All model training, preprocessing, hyperparameter tuning, MLflow tracking, and artifact export are implemented in [`notebooks/CareerLens_AI.ipynb`](../notebooks/CareerLens_AI.ipynb).

## Training Configurations
- `LIGHTWEIGHT_MODE = True`: Quick verification on free Colab CPU/T4 GPU (fewer epochs, `MAX_SEQ_LEN=256`).
- `LIGHTWEIGHT_MODE = False`: Full-epoch training (`MAX_SEQ_LEN=512` for DistilBERT, 20 epochs with early stopping for ANN, 14 epochs for RNN/LSTM/BiLSTM).

## Model Families Implemented
1. **Traditional ML Baselines:** TF-IDF (8,000 features, 1–2 n-grams, sublinear TF, fit on train only) + Logistic Regression & Linear SVM (`class_weight="balanced"`).
2. **Custom PyTorch ANN:** `Linear(8000→512) → ReLU → Dropout(0.35) → Linear(512→256) → ReLU → Dropout(0.35) → Output(24)` with `CrossEntropyLoss`, class weights, Adam, `ReduceLROnPlateau`, and early stopping.
3. **Sequential Models (RNN, LSTM, BiLSTM):** Word2Vec (100d, trained on training split only) initializing `nn.Embedding` + masked mean pooling + gradient clipping (`max_norm=1.0`).
4. **Transformer Fine-Tuning:** `distilbert-base-uncased` with `AdamW(lr=3e-5, weight_decay=0.01)`, linear warmup (10%), dynamic padding, and `torch.cuda.amp` mixed precision.
5. **Hybrid NER:** Pretrained `dslim/bert-base-NER` (`ORG`, `LOC`, `PER`) + O*NET-aligned skill dictionary + regex degree/certification/experience extractors.
6. **Semantic Matching:** `all-MiniLM-L6-v2` and `all-mpnet-base-v2` evaluated on STSB and the anonymized Resume–JD benchmark.

## Leakage Prevention
- Exact duplicate texts are removed prior to splitting.
- Stratified 70/15/15 split (`random_state=42`).
- TF-IDF, Word2Vec, vocabulary, and `LabelEncoder` are fit **only** on the training split.
