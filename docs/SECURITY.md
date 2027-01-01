# CareerLens AI — Security Controls

- **Password Hashing:** `bcrypt` with per-password salt (cost factor 12).
- **JWT Authentication:** Signed tokens with `iat` and `exp` claims (`HS256`, configurable expiration).
- **Resource Ownership:** Every resume, job description, and analysis query filters by `owner_id == current_user_id`.
- **File Upload Validation:** Enforces size limit (`MAX_UPLOAD_SIZE_MB=5`), extension allowlist (`.pdf`, `.docx`), and magic-byte signature verification (`%PDF-` and `PK\x03\x04`).
- **Rate Limiting & Headers:** Per-IP sliding-window rate limiter + `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`.
- **CORS:** Restricted to `ALLOWED_ORIGINS` from environment configuration (never `*` with credentials).
- **Artifact Integrity:** `manifest.json` SHA-256 checksums verified before loading trained model artifacts.
