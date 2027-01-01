# CareerLens AI

**Deep Learning Based Resume Intelligence & Semantic Job Matching System**

> **Disclaimer:** CareerLens AI is a resume improvement and document relevance assistant. It does not make automated hiring decisions, nor does it predict hiring probability, actual job competence, or guaranteed ATS outcomes.

## Overview

CareerLens AI is a full-stack AI/ML engineering system combining classical NLP baselines, custom PyTorch neural networks (ANN, RNN, LSTM, Bidirectional LSTM), Transformer fine-tuning (DistilBERT), Named Entity Recognition (hybrid Transformer + O*NET-aligned skill taxonomy), and Sentence-BERT semantic matching (`all-MiniLM-L6-v2` / `all-mpnet-base-v2`) with a FastAPI + PyMongo Async (MongoDB Atlas) backend and a React + Tailwind CSS frontend.

All model training, experimentation, evaluation, MLflow tracking, and artifact export live in a single reproducible Google Colab notebook: [`notebooks/CareerLens_AI.ipynb`](notebooks/CareerLens_AI.ipynb).

## Attribution & Inspiration

This project is an independent individual implementation inspired by the group project [Resume-and-Job-Description-Analyser](https://github.com/Atharv12377/Resume-and-Job-Description-Analyser.git). Because the reference repository has no explicit open-source license file, all backend, ML, and frontend code in CareerLens AI has been independently implemented from scratch without copying source files.

Key improvements over the reference project:
- Real trained Deep Learning models (PyTorch ANN, RNN, LSTM, BiLSTM, and DistilBERT) alongside TF-IDF baselines.
- Tokenizer-aware chunking instead of fixed word-count approximations.
- Multi-format resume parsing (PDF + DOCX) with magic-byte signature validation.
- Skill alias normalization and four-tier skill gap classification (Exact, Semantic, Related-but-unverified, Missing).
- Persistent user accounts, resume history, job descriptions, and analysis records in MongoDB Atlas via PyMongo Async.
- JWT authentication, resource ownership checks, rate limiting, and privacy-conscious data deletion.
- Strict artifact manifest & SHA-256 checksum verification (no fabricated predictions when artifacts are absent).

## Technology Stack

- **Deep Learning & NLP:** Python 3.12, PyTorch, Hugging Face `transformers`, `sentence-transformers`, `scikit-learn`, `gensim` (Word2Vec), `mlflow`
- **Backend:** FastAPI, Pydantic v2, PyMongo Async (`AsyncMongoClient`), `pdfplumber`, `python-docx`, `PyJWT`, `passlib`/`bcrypt`
- **Database:** MongoDB Atlas
- **Frontend:** React, Vite, Tailwind CSS, React Router, Axios, React Hook Form, Recharts, Lucide React
- **Optional LLM:** Google Gemini API (disabled by default; requires explicit opt-in)

## Repository Structure

```text
CareerLens-AI/
├── notebooks/
│   └── CareerLens_AI.ipynb       # Complete Colab training, evaluation & export notebook
├── backend/
│   ├── app/
│   │   ├── main.py               # FastAPI entry point & lifespan artifact loading
│   │   ├── config.py             # Environment validation & settings
│   │   ├── database.py           # PyMongo Async client & indexes
│   │   ├── models/               # Domain constants & DB document helpers
│   │   ├── schemas/              # Pydantic request/response schemas
│   │   ├── routes/               # Auth, resumes, jobs, analyses, models, system
│   │   ├── services/             # Parsing, matching, gap analysis, recommendations
│   │   ├── ml/                   # Artifact loader, classifiers, SBERT, NER
│   │   ├── middleware/           # Rate limiting & security headers
│   │   └── utils/                # Security, JWT, file validation, PII redaction
│   ├── artifacts/                # Exported Colab model artifacts (gitignored)
│   ├── tests/                    # Pytest unit & integration tests
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/           # Reusable UI components & charts
│   │   ├── pages/                # 10 application pages + Model Laboratory
│   │   ├── services/             # Axios API client
│   │   ├── hooks/                # Custom hooks
│   │   ├── context/              # Auth & Theme contexts
│   │   └── utils/                # Formatting & validation helpers
│   ├── package.json
│   └── .env.example
├── docs/                         # Detailed engineering, evaluation & interview docs
├── scripts/                      # Evaluation benchmark & utility scripts
├── README.md
├── PROJECT_PLAN.md
├── PROGRESS.md
├── ARCHITECTURE.md
├── DATASET_REPORT.md
├── .gitignore
└── .env.example
```

## Quick Start

### 1. Train & Export Models in Google Colab
See [`docs/COLAB_GUIDE.md`](docs/COLAB_GUIDE.md) for step-by-step instructions to run `notebooks/CareerLens_AI.ipynb`, generate `careerlens_artifacts.zip`, and extract it into `backend/artifacts/`.

### 2. Backend Setup
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env with your MongoDB Atlas URI and SECRET_KEY
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend Setup
```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

## Documentation Index

- [`PROJECT_PLAN.md`](PROJECT_PLAN.md) — Phased implementation plan & acceptance criteria
- [`PROGRESS.md`](PROGRESS.md) — Live phase completion tracker
- [`ARCHITECTURE.md`](ARCHITECTURE.md) — System & ML architecture
- [`DATASET_REPORT.md`](DATASET_REPORT.md) — Dataset research, licenses, schemas & checksums
- [`docs/MODEL_TRAINING.md`](docs/MODEL_TRAINING.md) — Training methodology & architectures
- [`docs/FULL_TRAINING_REPORT.md`](docs/FULL_TRAINING_REPORT.md) — Verified full-training metrics (`DistilBERT` test macro F1: `0.7742`, accuracy: `0.8390`)
- [`docs/FINAL_INTEGRATION_REPORT.md`](docs/FINAL_INTEGRATION_REPORT.md) — Artifact installation, environment compatibility & integration status
- [`docs/LIVE_MONGODB_INTEGRATION_REPORT.md`](docs/LIVE_MONGODB_INTEGRATION_REPORT.md) — Live MongoDB Atlas & browser E2E verification
- [`docs/RESOURCE_BENCHMARK_REPORT.md`](docs/RESOURCE_BENCHMARK_REPORT.md) — Local CPU RAM (`1,110.3 MB` peak) & latency benchmarks
- [`docs/MODEL_OPTIMIZATION_REPORT.md`](docs/MODEL_OPTIMIZATION_REPORT.md) — DistilBERT ONNX UINT8 quantization (`132.49 MB`, `1.93x`, `83.90%` test acc, `318–328 MB` steady RSS / `401.20 MB` startup peak)
- [`docs/LIGHTWEIGHT_DEPLOYMENT.md`](docs/LIGHTWEIGHT_DEPLOYMENT.md) — Render native Python provisioning & RAM assessment
- [`docs/DEPLOYMENT_READINESS.md`](docs/DEPLOYMENT_READINESS.md) — Hosting requirements & environment specification
- [`docs/MODEL_EVALUATION.md`](docs/MODEL_EVALUATION.md) — Evaluation methodology & metrics
- [`docs/MODEL_CARD.md`](docs/MODEL_CARD.md) — Model cards, intended use & limitations
- [`docs/API_DOCUMENTATION.md`](docs/API_DOCUMENTATION.md) — REST API reference
- [`docs/DATABASE_SCHEMA.md`](docs/DATABASE_SCHEMA.md) — MongoDB Atlas collections & indexes
- [`docs/SECURITY.md`](docs/SECURITY.md) & [`docs/PRIVACY.md`](docs/PRIVACY.md) — Security controls & PII handling
- [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) — Non-Docker deployment guide (Vercel + Render + Atlas)
- [`docs/COLAB_GUIDE.md`](docs/COLAB_GUIDE.md) — Google Colab execution & artifact export guide
- [`docs/TEST_REPORT.md`](docs/TEST_REPORT.md) — Automated test results
- [`docs/INTERVIEW_GUIDE.md`](docs/INTERVIEW_GUIDE.md) — AI/ML interview preparation & resume bullets
- [`docs/LIMITATIONS.md`](docs/LIMITATIONS.md) — Known system & model limitations
