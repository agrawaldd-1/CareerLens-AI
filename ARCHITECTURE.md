# CareerLens AI — System Architecture

## 1. High-Level Architecture

CareerLens AI separates **offline model training** (Google Colab) from **online inference & application serving** (FastAPI + MongoDB Atlas + React).

```text
┌─────────────────────────────────────────────────────────────────────────┐
│                     OFFLINE TRAINING (Google Colab)                     │
│  notebooks/CareerLens_AI.ipynb                                          │
│  Datasets → Cleaning & Splits → ML/ANN/BiLSTM/DistilBERT/NER/SBERT      │
│  → MLflow Tracking → careerlens_artifacts.zip (checkpoints + manifest)  │
└───────────────────────────────────┬─────────────────────────────────────┘
                                    │ Manual ZIP download & extract
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                   ONLINE SERVING (FastAPI + PyMongo Async)              │
│  Startup Lifespan: Load manifest.json → Verify SHA-256 → Load Models    │
│                                                                         │
│  React + Tailwind SPA  ──(HTTPS/JWT)──►  FastAPI Routes                 │
│                                            ├── Auth & Ownership Guard   │
│                                            ├── PDF/DOCX Parser & Sections│
│                                            ├── ML Inference Engine      │
│                                            ├── Hybrid Matching & Gaps   │
│                                            └── PyMongo Async ──► Atlas  │
└─────────────────────────────────────────────────────────────────────────┘
```

## 2. Reference Project Audit & Improvements

Reference inspiration: `Atharv12377/Resume-and-Job-Description-Analyser` (no explicit license; independently re-implemented).

| Aspect | Reference Project | CareerLens AI |
|---|---|---|
| ML / Deep Learning | Pretrained `all-mpnet-base-v2` only | Trained TF-IDF baselines, PyTorch ANN, RNN, LSTM, BiLSTM, DistilBERT, Hybrid NER, SBERT (`MiniLM` & `MPNet`) |
| Training Pipeline | None | Full 27-section Colab notebook with MLflow, hyperparameter tuning & SHA-256 artifact export |
| File Parsing | PDF only (`pdfplumber`) | PDF (`pdfplumber`) + DOCX (`python-docx`) + magic-byte validation |
| Chunking | ~290 word approximation | Tokenizer-aware chunking respecting model `max_seq_length` |
| Skill Matching | Exact + embedding fallback | Skill alias normalization + 4-tier classification (Exact, Semantic, Related, Missing) |
| Persistence | Stateless | MongoDB Atlas via PyMongo Async (`AsyncMongoClient`) with 7 collections |
| Security | Open CORS (`*`), no auth | JWT auth, PBKDF2/bcrypt passwords, ownership checks, rate limiting, restricted CORS |
| Deployment | Docker | Non-Docker (Vercel + Render + MongoDB Atlas) |

## 3. Matching Engine Weights (Initial Heuristic Configuration)

- Technical Skills Alignment: **40%**
- Semantic Document & Section Relevance: **25%**
- Project & Responsibility Relevance: **15%**
- Experience Evidence: **10%**
- Education & Qualifications: **10%**

> **Note:** These are initial heuristic weights, configurable via `backend/artifacts/matching_config.json` or application settings, and not presented as hiring probabilities.
