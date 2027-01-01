"""API integration tests for auth, ownership isolation, file validation, and analysis."""

import io
from docx import Document


def _make_docx_bytes(text: str) -> bytes:
    doc = Document()
    doc.add_paragraph("Skills")
    doc.add_paragraph(text)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _register_and_login(client, email: str, name: str = "Test User") -> str:
    resp = client.post("/api/auth/register", json={"name": name, "email": email, "password": "Password123!"})
    assert resp.status_code == 201
    return resp.json()["access_token"]


def test_health_and_ready(client):
    r1 = client.get("/health")
    assert r1.status_code == 200
    assert r1.json()["status"] == "ok"

    r2 = client.get("/ready")
    assert r2.status_code == 200
    assert "artifacts_loaded" in r2.json()


def test_auth_and_cross_user_isolation(client):
    tok_a = _register_and_login(client, "alice@example.com", "Alice")
    tok_b = _register_and_login(client, "bob@example.com", "Bob")

    me_resp = client.get("/api/auth/me", headers={"Authorization": f"Bearer {tok_a}"})
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == "alice@example.com"

    # Alice uploads a valid DOCX resume
    docx_bytes = _make_docx_bytes("Python, FastAPI, PyTorch, MongoDB, React, Tailwind CSS, 3 years of experience.")
    up_resp = client.post(
        "/api/resumes/upload",
        headers={"Authorization": f"Bearer {tok_a}"},
        files={"file": ("alice_resume.docx", docx_bytes, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    assert up_resp.status_code == 201
    resume_id = up_resp.json()["id"]
    assert "python" in up_resp.json()["extracted_skills"]

    # Bob cannot access or delete Alice's resume
    get_b = client.get(f"/api/resumes/{resume_id}", headers={"Authorization": f"Bearer {tok_b}"})
    assert get_b.status_code == 404
    del_b = client.delete(f"/api/resumes/{resume_id}", headers={"Authorization": f"Bearer {tok_b}"})
    assert del_b.status_code == 404


def test_file_signature_validation_rejects_fake_pdf(client):
    tok = _register_and_login(client, "validator@example.com")
    resp = client.post(
        "/api/resumes/upload",
        headers={"Authorization": f"Bearer {tok}"},
        files={"file": ("malicious.pdf", b"NOT_A_REAL_PDF_HEADER", "application/pdf")},
    )
    assert resp.status_code == 422


def test_end_to_end_job_analysis_and_deletion(client):
    tok = _register_and_login(client, "e2e@example.com")
    headers = {"Authorization": f"Bearer {tok}"}

    docx_bytes = _make_docx_bytes("Python, PyTorch, FastAPI, MongoDB, Git, REST API.")
    up = client.post("/api/resumes/upload", headers=headers, files={"file": ("cv.docx", docx_bytes, "application/octet-stream")})
    assert up.status_code == 201
    resume_id = up.json()["id"]

    job = client.post(
        "/api/jobs",
        headers=headers,
        json={
            "title": "ML Engineer",
            "description": "Build PyTorch NLP models and FastAPI services backed by MongoDB.",
            "required_skills": ["Python", "PyTorch", "FastAPI", "MongoDB", "Kubernetes"],
            "preferred_skills": ["Docker"],
        },
    )
    assert job.status_code == 201
    job_id = job.json()["id"]

    analysis = client.post("/api/analyze", headers=headers, json={"resume_id": resume_id, "job_id": job_id})
    assert analysis.status_code == 201
    data = analysis.json()
    assert data["overall_compatibility_score"] > 0
    assert any(m["skill"] == "python" for m in data["matched_skills"])
    assert any(m["skill"] == "kubernetes" for m in data["missing_skills"])

    # Batch limit enforcement (>5)
    batch_fail = client.post(
        "/api/analyze/batch",
        headers=headers,
        json={"resume_ids": [resume_id] * 6, "job_id": job_id},
    )
    assert batch_fail.status_code == 422

    # Delete analysis
    del_a = client.delete(f"/api/analyses/{data['id']}", headers=headers)
    assert del_a.status_code == 204


def test_untrained_classify_returns_503(client):
    tok = _register_and_login(client, "mlcheck@example.com")
    resp = client.post(
        "/api/models/classify",
        headers={"Authorization": f"Bearer {tok}"},
        json={"text": "Experienced Python FastAPI ML Engineer working with PyTorch and NLP pipelines."},
    )
    assert resp.status_code == 503
