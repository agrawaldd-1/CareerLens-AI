# CareerLens AI — Non-Docker Deployment Guide

## Architecture
- **Frontend:** Vercel (React + Vite static build)
- **Backend:** Render (Python Web Service, no Docker)
- **Database:** MongoDB Atlas (M0 Free Tier or higher)

## Resource & Memory Verification (Free Tier)
Render's free Python instance provides **512 MB RAM**. Loading DistilBERT (~260 MB) + MPNet (~438 MB) + PyTorch simultaneously exceeds 512 MB RAM.
Therefore, for free-tier hosting:
1. Set `LOAD_PRETRAINED_SBERT=false` (uses lightweight TF-IDF cosine fallback) OR use `all-MiniLM-L6-v2` (~90 MB) on a 1 GB+ tier.
2. Load only the lightweight champion classifier (`TF-IDF + LogisticRegression`, <10 MB) on 512 MB free instances, and reserve full DistilBERT/BiLSTM serving for instances with ≥ 2 GB RAM.

## Frontend (Vercel)
- Root Directory: `frontend`
- Build Command: `npm run build`
- Output Directory: `dist`
- Environment Variable: `VITE_API_BASE_URL=https://<your-render-backend>.onrender.com`

## Backend (Render)
- Root Directory: `backend`
- Build Command: `pip install -r requirements.txt`
- Start Command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Required Env Vars: `SECRET_KEY`, `MONGODB_URI`, `MONGODB_DB_NAME`, `ALLOWED_ORIGINS` (set to your Vercel domain), `LOAD_PRETRAINED_SBERT=false`, `GEMINI_ENABLED=false`.
