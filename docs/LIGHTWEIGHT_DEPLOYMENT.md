# CareerLens AI — Lightweight Native Deployment Guide (Render + Vercel + Atlas)

> **Status:** Deployment specification prepared; no external Render/Vercel services have been created.

## 1. Verified Render Free Constraints (Official Docs)
- **RAM / CPU:** 512 MB RAM, ~0.1 fractional CPU.
- **Ephemeral Filesystem:** Local files are wiped on every redeploy, restart, or spin-down (15 min inactivity). Persistent disks require paid plans.
- **Cold Start:** ~50–60s wake-up with port-scan timeout if startup blocks too long.

## 2. Native Python Render Configuration (No Docker)
- **Root Directory:** `backend`
- **Build Command:** `pip install -r requirements-lightweight.txt`
- **Pre-Start / Start Command:**
  `python ../scripts/provision_artifacts.py && uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1`
- **Required Environment Variables:**
  - `INFERENCE_PROFILE=lightweight`
  - `ARTIFACTS_DIR=./artifacts_lightweight`
  - `LOAD_PRETRAINED_SBERT=false`
  - `ONNX_INTRA_OP_THREADS=1`
  - `ONNX_INTER_OP_THREADS=1`
  - `MAX_CONCURRENT_INFERENCES=2`
  - `MONGODB_URI`, `MONGODB_DB_NAME=careerlens_ai`, `SECRET_KEY`, `ALLOWED_ORIGINS=<exact Vercel URL>`, `GEMINI_ENABLED=false`
  - `ARTIFACTS_DOWNLOAD_URL` + `ARTIFACTS_ZIP_SHA256` (for ephemeral filesystem provisioning via `scripts/provision_artifacts.py`)

## 3. Render Free GO/NO-GO Assessment
- **Render 512 MB Free:** **CONDITIONAL / NO-GO WITHOUT LINUX CGROUP VERIFICATION** (preliminary Windows RSS `416.4 MB`, private `640.2 MB`; exceeds `<= 400 MB` target).
- **1 GB+ RAM Instance:** **GO** for `lightweight` profile (`distilbert-onnx-int8` + `tfidf-cosine-fallback`).
- **2 GB+ RAM Instance:** **GO** for `full` profile (`DistilBERT` + `SBERT MPNet` + all 7 classifiers).
