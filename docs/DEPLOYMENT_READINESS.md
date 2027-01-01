# CareerLens AI — Deployment Readiness Specification

> **Status:** Local acceptance complete. External cloud deployment has **not** been executed.

## 1. Runtime Commands
- **Backend (Render / Python Web Service, no Docker):**
  `uvicorn app.main:app --host 0.0.0.0 --port $PORT` (run from `backend/`)
- **Frontend (Vercel static build):**
  `npm run build` (from `frontend/`, output directory `dist/`)

## 2. Required Environment Variables
- **Backend:** `APP_ENV=production`, `SECRET_KEY` (64-char random hex), `JWT_ALGORITHM=HS256`, `JWT_EXPIRE_MINUTES=60`, `MONGODB_URI`, `MONGODB_DB_NAME=careerlens_ai`, `ALLOWED_ORIGINS` (exact Vercel origin), `ARTIFACTS_DIR=./artifacts`, `LOAD_PRETRAINED_SBERT=true` (on ≥ 2 GB RAM) or `false` (on constrained RAM), `GEMINI_ENABLED=false`.
- **Frontend:** `VITE_API_BASE_URL` (exact backend URL).

## 3. Artifact Delivery & Security
- Model weights (`backend/artifacts/`, `backend/artifacts_smoke/`) and ZIPs remain gitignored.
- At startup, `ArtifactManager` validates `schema_version == 2`, `training_status`, `19/19` SHA-256 checksums, path safety, and architecture dimensions before marking `model_ready = true`.
- DistilBERT loads with `local_files_only=True`; SBERT `all-mpnet-base-v2` caches locally when `LOAD_PRETRAINED_SBERT=true`.
- **Persistent Storage:** ~310 MB disk for `backend/artifacts/` + ~440 MB Hugging Face cache when SBERT MPNet is enabled.
- **Hosting RAM Requirement:** Minimum **2 GB RAM** for DistilBERT + SBERT MPNet (`1,110.3 MB` measured peak RSS).
