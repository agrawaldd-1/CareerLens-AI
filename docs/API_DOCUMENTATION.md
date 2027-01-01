# CareerLens AI — REST API Documentation

Interactive OpenAPI/Swagger documentation is served automatically at `/docs` and `/redoc` when the FastAPI server is running.

## Endpoints

### System
- `GET /health` — Server status and active semantic model.
- `GET /ready` — Database connection status, artifact verification, and model readiness.

### Authentication (`/api/auth`)
- `POST /api/auth/register` — Register account (`name`, `email`, `password` min 8 chars) → JWT.
- `POST /api/auth/login` — Authenticate → JWT.
- `GET /api/auth/me` — Return current authenticated user profile.

### Resumes (`/api/resumes`)
- `POST /api/resumes/upload` — Upload `.pdf` or `.docx` (magic-byte & size validated) → extracted text, sections, skills, entities, and classification (when artifacts loaded).
- `GET /api/resumes?page=1&page_size=10` — Paginated user resumes.
- `GET /api/resumes/{id}` — Single resume (owner-only).
- `DELETE /api/resumes/{id}` — Delete resume (owner-only).

### Job Descriptions (`/api/jobs`)
- `POST /api/jobs` — Create structured JD.
- `GET /api/jobs?page=1&page_size=10` — Paginated user JDs.
- `GET /api/jobs/{id}` — Single JD (owner-only).
- `DELETE /api/jobs/{id}` — Delete JD (owner-only).

### Analyses (`/api/analyze`, `/api/analyses`)
- `POST /api/analyze` — Run hybrid matching & 4-tier skill gap analysis.
- `POST /api/analyze/batch` — Compare up to `MAX_BATCH_SIZE` (5) resumes against a JD.
- `GET /api/analyses?page=1&page_size=10&search=` — Paginated & searchable analysis history.
- `GET /api/analyses/{id}` — Single analysis detail (owner-only).
- `DELETE /api/analyses/{id}` — Delete analysis & associated recommendations.

### Models (`/api/models`)
- `GET /api/models` — Artifact readiness, `manifest.json` verification status, champion models.
- `GET /api/models/metrics` — Verified metrics from `metrics_summary.json`.
- `POST /api/models/classify` — Classify raw text (returns `503` if trained artifacts are not loaded).
