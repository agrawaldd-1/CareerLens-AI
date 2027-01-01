# CareerLens AI — Lightweight Native Deployment Guide (Render + Vercel + Atlas)

> **Status:** Deployment specification prepared; no external Render/Vercel services have been created.

## 1. Verified Render Free Constraints (Official Docs)
- **RAM / CPU:** 512 MB RAM, ~0.1 fractional CPU.
- **Ephemeral Filesystem:** Local files are wiped on every redeploy, restart, or spin-down (15 min inactivity). Persistent disks require paid plans.
- **Cold Start:** ~50–60s wake-up with port-scan timeout if startup blocks too long.

## 2. Native Python Render Configuration (No Docker)
- **Root Directory:** `backend`
- **Build Command:** `pip install -r requirements-lightweight.txt`
- **Start Command:**
  `python ../scripts/provision_artifacts.py && uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1`
- **Required Environment Variables:**
  - `INFERENCE_PROFILE=lightweight`
  - `ARTIFACTS_DIR=./artifacts_lightweight`
  - `LOAD_PRETRAINED_SBERT=false`
  - `ONNX_INTRA_OP_THREADS=1`
  - `ONNX_INTER_OP_THREADS=1`
  - `ONNX_ENABLE_CPU_MEM_ARENA=false`
  - `ONNX_ENABLE_MEM_PATTERN=false`
  - `MAX_CONCURRENT_INFERENCES=1`
  - `INFERENCE_QUEUE_TIMEOUT_SECONDS=10.0`
  - `MONGODB_URI`, `MONGODB_DB_NAME=careerlens_ai`, `SECRET_KEY`, `ALLOWED_ORIGINS=<exact Vercel URL>`, `GEMINI_ENABLED=false`
  - `ARTIFACTS_DOWNLOAD_URL` + `ARTIFACTS_ZIP_SHA256=911afd289b68e31ee6ef8235175a01ab9c0f086bcbec3193beefe5fbbb4f2efa` (for `careerlens_artifacts_lightweight.zip`, `52.16 MB`)

## 3. Hardened Ephemeral Provisioning (`scripts/provision_artifacts.py`)
- Never logs private download URLs.
- Verifies ZIP SHA-256 and ZIP CRC (`testzip()`), blocks path traversal, stages into a temporary directory, validates `manifest.json` + all file SHA-256s via `ArtifactManager`, and atomically swaps into `ARTIFACTS_DIR`.
- Recommended free artifact hosting: private GitHub Release asset or Hugging Face private repo/signed URL (never commit weights to Git).

## 4. Render Free 512 MB GO/NO-GO Assessment
- **Render 512 MB Free:** **CONDITIONAL GO (Pending Colab Full-Val Accuracy Gate & Linux Cgroup Check)** — Preliminary Windows sustained/concurrent peak RSS is **`334.0 MB`** (`<= 350 MB` stretch goal, `178 MB` below `512 MB` limit) with `0` memory growth across 20 repeated + 4 concurrent 512-token inferences. Full-validation INT8 accuracy (`Section 18` in Colab) and Linux cgroup peak RSS on Render deploy must be verified before production sign-off.
