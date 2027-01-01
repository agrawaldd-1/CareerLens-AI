# CareerLens AI — Implementation Plan & Acceptance Criteria

## Phase Overview & Acceptance Criteria

| Phase | Scope | Acceptance Criteria |
|---|---|---|
| **0. Audit & Init** | Inspect workspace, reference repo, licenses; initialize Git and root docs | Git repo initialized on `main`; reference repo limitations & licensing documented; root docs created. |
| **1. Architecture** | Establish folder structure for `notebooks/`, `backend/`, `frontend/`, `docs/`, `scripts/` | Baseline directory structure matches specification; no Docker/Postgres/Express files. |
| **2. Dataset Research** | Verify Kaggle, DataTurks, STSB, O*NET, and Resume-JD benchmark | Every dataset has source URL, license, schema, limitations, privacy notes; unlicensed DataTurks not bundled. |
| **3–18. Colab Notebook** | Single sequential `CareerLens_AI.ipynb` covering EDA, 5 preprocessing pipelines, splits, ML baselines, ANN, RNN/LSTM/BiLSTM, DistilBERT, NER, SBERT, matching, tuning, MLflow, explainability, and ZIP export | Valid nbformat v4 JSON; all code cells parse cleanly; reproducible seeds; fit-on-train-only; `manifest.json` with SHA-256 checksums. |
| **19–21. FastAPI + MongoDB + Security** | Modular FastAPI backend, PyMongo Async (`AsyncMongoClient`), JWT auth, PDF/DOCX magic-byte validation, ML artifact loader, hybrid matching, rate limiting | Backend starts cleanly; `/health` & `/ready` work; missing artifacts return clear 503 unavailable status; ownership enforced on all user routes. |
| **22–23. React Frontend** | React + Vite + Tailwind CSS app with 10 pages, Recharts, React Hook Form, Auth/Theme contexts | Responsive UI; light/dark theme; Model Laboratory displays only verified metrics or clear untrained state; `npm run build` succeeds. |
| **24–25. Testing & Optimization** | Pytest ML/backend/integration tests, Vitest frontend tests, ESLint, inference caching & indexes | All automated tests run and pass without fabricated counts; lint & build pass. |
| **26–28. Deployment & Docs** | Vercel + Render + Atlas non-Docker guide, 16 documentation files, Interview Guide | All docs accurate to actual implementation; deployment memory/size limits verified. |
| **29–30. Final Audit & Git** | Feature classification audit, phase-wise commits, final report | Every feature classified honestly; no secrets or resumes committed; clean `git status`. |
