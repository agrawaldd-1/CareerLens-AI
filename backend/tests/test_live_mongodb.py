"""Opt-in live MongoDB Atlas integration & isolation tests.

Run explicitly with: RUN_LIVE_MONGODB_TESTS=1 pytest tests/test_live_mongodb.py -v
Standard pytest runs skip this file unless RUN_LIVE_MONGODB_TESTS=1 is set.
"""

import io
import os
import uuid
import pytest
from bson import ObjectId
from docx import Document
from fastapi.testclient import TestClient

from app.main import create_app

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_LIVE_MONGODB_TESTS") != "1",
    reason="Opt-in live MongoDB tests disabled (set RUN_LIVE_MONGODB_TESTS=1 to run).",
)


def _make_docx_bytes(text: str) -> bytes:
    doc = Document()
    doc.add_paragraph("Skills")
    doc.add_paragraph(text)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def test_live_mongodb_full_lifecycle_and_isolation():
    run_id = uuid.uuid4().hex[:8]
    email_a = f"live_a_{run_id}@example.com"
    email_b = f"live_b_{run_id}@example.com"
    password = "LiveTestPassword123!"

    app = create_app()
    with TestClient(app) as client:
        from app.database import db_manager
        from app.ml.semantic_matcher import semantic_engine
        from app.config import get_settings

        assert db_manager.connected is True

        # 1. Startup readiness & model endpoints
        r_health = client.get("/health")
        assert r_health.status_code == 200
        assert r_health.json()["status"] == "ok"

        r_ready = client.get("/ready")
        assert r_ready.status_code == 200
        ready = r_ready.json()
        assert ready["database_ready"] is True
        assert ready["application_ready"] is True
        assert ready["model_ready"] is True
        assert ready["artifacts_loaded"] is True
        assert ready["manifest_verified"] is True
        assert ready["training_status"] == "COMPLETED"
        assert ready["is_smoke_artifact"] is False
        assert ready["model_version"] == "1.1.0"

        r_models = client.get("/api/models")
        assert r_models.status_code == 200
        m = r_models.json()
        assert m["champion_models"]["classification"] == "distilbert"
        assert m["semantic_model"] == "sentence-transformers/all-mpnet-base-v2"

        r_metrics = client.get("/api/models/metrics")
        assert r_metrics.status_code == 200
        assert r_metrics.json()["champion_test_metrics"]["classifier_id"] == "distilbert"

        # 2. Authentication: Register A & B, duplicate email 409, login, invalid/missing token 401
        reg_a = client.post("/api/auth/register", json={"name": "Live User A", "email": email_a, "password": password})
        assert reg_a.status_code == 201
        tok_a = reg_a.json()["access_token"]
        uid_a = reg_a.json()["user"]["id"]

        dup_a = client.post("/api/auth/register", json={"name": "Dup A", "email": email_a, "password": password})
        assert dup_a.status_code == 409

        login_a = client.post("/api/auth/login", json={"email": email_a, "password": password})
        assert login_a.status_code == 200
        tok_a = login_a.json()["access_token"]

        reg_b = client.post("/api/auth/register", json={"name": "Live User B", "email": email_b, "password": password})
        assert reg_b.status_code == 201
        tok_b = reg_b.json()["access_token"]
        uid_b = reg_b.json()["user"]["id"]

        assert client.get("/api/auth/me").status_code == 401
        assert client.get("/api/auth/me", headers={"Authorization": "Bearer invalid.jwt.token"}).status_code == 401
        assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {tok_a}"}).status_code == 200

        h_a = {"Authorization": f"Bearer {tok_a}"}
        h_b = {"Authorization": f"Bearer {tok_b}"}

        try:
            # 3. Invalid PDF rejected, valid DOCX uploaded & classified
            bad_pdf = client.post(
                "/api/resumes/upload",
                headers=h_a,
                files={"file": ("fake.pdf", b"NOT_A_PDF", "application/pdf")},
            )
            assert bad_pdf.status_code == 422

            docx_a = _make_docx_bytes("Python, PyTorch, FastAPI, MongoDB, React, Git, REST API.")
            up_a = client.post(
                "/api/resumes/upload",
                headers=h_a,
                files={"file": ("live_a.docx", docx_a, "application/octet-stream")},
            )
            assert up_a.status_code == 201
            res_a = up_a.json()
            rid_a = res_a["id"]
            assert res_a["predicted_category"] is not None
            assert len(res_a["top_predictions"]) == 3
            assert "python" in res_a["extracted_skills"]

            # 4. Job description creation & persistence
            job_a = client.post(
                "/api/jobs",
                headers=h_a,
                json={
                    "title": f"Live ML Engineer {run_id}",
                    "description": "Build PyTorch NLP pipelines and FastAPI services.",
                    "required_skills": ["Python", "PyTorch", "Angular", "Kubernetes"],
                    "preferred_skills": ["Docker"],
                    "responsibilities": "Train and serve NLP models.",
                    "qualifications": "B.S. in Computer Science.",
                },
            )
            assert job_a.status_code == 201
            jid_a = job_a.json()["id"]

            # 5. Live Resume-JD matching with SBERT MPNet
            ana_a = client.post("/api/analyze", headers=h_a, json={"resume_id": rid_a, "job_id": jid_a})
            assert ana_a.status_code == 201
            a_data = ana_a.json()
            aid_a = a_data["id"]
            assert a_data["model_versions"]["semantic_matcher"] == "sentence-transformers/all-mpnet-base-v2"
            assert a_data["skill_coverage_percent"] == 40.0
            assert any(r["skill"] == "angular" for r in a_data["related_skills"])
            assert any(ms["skill"] == "kubernetes" for ms in a_data["missing_skills"])

            # Verify TF-IDF fallback works when SBERT is disabled
            orig_flag = get_settings().load_pretrained_sbert
            try:
                get_settings().load_pretrained_sbert = False
                semantic_engine.load_sbert_if_enabled()
                assert semantic_engine.active_semantic_model_name == "tfidf-cosine-fallback"
            finally:
                get_settings().load_pretrained_sbert = orig_flag
                semantic_engine.load_sbert_if_enabled()

            # 6. Cross-user isolation (User B cannot access/delete User A's records; invalid IDs return 404)
            for path in (f"/api/resumes/{rid_a}", f"/api/jobs/{jid_a}", f"/api/analyses/{aid_a}"):
                assert client.get(path, headers=h_b).status_code == 404
                assert client.delete(path, headers=h_b).status_code == 404
            assert client.get("/api/resumes/not-a-valid-oid", headers=h_b).status_code == 404

            # 7. User A deletes their own records via API
            assert client.delete(f"/api/analyses/{aid_a}", headers=h_a).status_code == 204
            assert client.delete(f"/api/jobs/{jid_a}", headers=h_a).status_code == 204
            assert client.delete(f"/api/resumes/{rid_a}", headers=h_a).status_code == 204
        finally:
            import asyncio
            from pymongo import AsyncMongoClient

            async def _cleanup():
                uri = get_settings().mongodb_uri
                db_name = get_settings().mongodb_db_name
                if uri:
                    c = AsyncMongoClient(uri, serverSelectionTimeoutMS=5000)
                    try:
                        db = c[db_name]
                        for col in ("analyses", "recommendations", "job_descriptions", "resumes"):
                            await db[col].delete_many({"owner_id": {"$in": [uid_a, uid_b]}})
                        await db["users"].delete_many({"_id": {"$in": [ObjectId(uid_a), ObjectId(uid_b)]}})
                    finally:
                        await c.close()

            asyncio.run(_cleanup())
