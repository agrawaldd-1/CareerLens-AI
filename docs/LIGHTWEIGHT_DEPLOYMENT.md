# CareerLens AI — Lightweight Native Deployment Guide (Render + Vercel + Atlas)

> **Status:** Deployment configuration (`render.yaml`, `frontend/vercel.json`) prepared; no external Render/Vercel services have been created or deployed.

## 1. Verified Render Free Constraints
- **RAM / CPU:** 512 MB RAM hard cgroup limit, ~0.1 fractional CPU.
- **Ephemeral Filesystem:** Local files are wiped on every redeploy, restart, or spin-down (15 min inactivity). Persistent disks require paid plans.
- **No Docker / No Credit Card:** Native Python `runtime: python`, `plan: free`.

## 2. Native Python Render Configuration (`render.yaml`)
- **Root Directory:** `.` (repository root)
- **Build Command:** `pip install --no-cache-dir -r backend/requirements-lightweight.txt`
- **Start Command:**
  `python scripts/provision_artifacts.py && uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port $PORT --workers 1`
- **Verified Lightweight Bundle (`v1.3.0-lightweight`, `distilbert-onnx-uint8-standard`):**
  - Archive: `careerlens_artifacts_lightweight.zip` (`114,908,171` bytes / `109.58 MB`, 9 verified files + `manifest.json`)
  - ZIP SHA-256: `0c99a751b4f0ef8d5e6f7a60ea2b340315765665cf411d791d6e2f3b24d5a78b`
  - Model SHA-256 (`distilbert_uint8.onnx`): `8e1d89b7e0d7db8e560f4205f097f5c138521ce498adbc8b38ac5ae5df5d6db1`
  - GitHub Release URL: `https://github.com/agrawaldd-1/CareerLens-AI/releases/download/v1.3.0-lightweight/careerlens_artifacts_lightweight.zip`
- **Required Environment Variables:**
  - `APP_ENV=production`
  - `INFERENCE_PROFILE=lightweight`
  - `ARTIFACTS_DIR=backend/artifacts_lightweight`
  - `LOAD_PRETRAINED_SBERT=false` (`tfidf-cosine-fallback`)
  - `ONNX_INTRA_OP_THREADS=1`, `ONNX_INTER_OP_THREADS=1`
  - `ONNX_ENABLE_CPU_MEM_ARENA=false`, `ONNX_ENABLE_MEM_PATTERN=false`
  - `MAX_CONCURRENT_INFERENCES=1`
  - `MONGODB_URI`, `MONGODB_DB_NAME=careerlens_ai`, `SECRET_KEY`, `ALLOWED_ORIGINS=<exact Vercel URL>`, `GEMINI_ENABLED=false`
  - `ARTIFACTS_DOWNLOAD_URL=https://github.com/agrawaldd-1/CareerLens-AI/releases/download/v1.3.0-lightweight/careerlens_artifacts_lightweight.zip` + `ARTIFACTS_ZIP_SHA256=0c99a751b4f0ef8d5e6f7a60ea2b340315765665cf411d791d6e2f3b24d5a78b`

## 3. Vercel Frontend Configuration (`frontend/vercel.json`)
- **Root Directory:** `frontend`
- **Build Command:** `npm run build` (`dist/`)
- **Environment Variable:** `VITE_API_BASE_URL=<Render service URL>`
- SPA rewrite configured for React Router (`/ -> /index.html`).

## 4. Render Free 512 MB GO/NO-GO Assessment
- **GO/NO-GO:** **CONDITIONAL GO (Pending Linux Cgroup Verification on Render Free)**
  - **Passed:** Colab UINT8 validation (`83.71%` acc, `75.62%` macro F1, `96.35%` agreement) and held-out test (`83.90%` acc, `77.49%` macro F1, `98.31%` agreement), `6/6` lightweight inference parity, `22/22` lightweight pytest, live MongoDB Atlas CRUD/isolation, and `0` heavy ML imports (`torch`/`transformers`/`sentence_transformers`).
  - **Risk / Requirement:** Preliminary Windows steady-state RSS is `318.45–328.06 MB`, but Windows startup OS Peak RSS reached `401.20 MB` and Windows Private Commit reached `507.53–516.32 MB`. Because `distilbert_uint8.onnx` is `132.49 MB`, Linux cgroup RSS/working-set behavior on Render's 512 MB container must be verified during initial deploy.
