"""API integration tests for auth, ownership isolation, file validation, model dispatch, and analysis."""

import io
import os
import pytest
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
    from app.ml.artifact_manager import artifact_manager

    r1 = client.get("/health")
    assert r1.status_code == 200
    assert r1.json()["status"] == "ok"

    artifact_manager._reset_state("Model artifacts have not been loaded yet.")
    r2 = client.get("/ready")
    assert r2.status_code == 503
    body = r2.json()
    assert body["status"] == "degraded"
    assert "artifacts_loaded" in body
    assert body["model_ready"] is False
    assert body["database_ready"] is False
    assert body["application_ready"] is False
    assert body["training_status"] == "NOT_TRAINED"


def test_models_status_and_metrics_when_untrained(client):
    from app.ml.artifact_manager import artifact_manager

    artifact_manager._reset_state("Model artifacts have not been loaded yet.")
    r_status = client.get("/api/models")
    assert r_status.status_code == 200
    s = r_status.json()
    assert s["artifacts_loaded"] is False
    assert s["training_status"] == "NOT_TRAINED"
    assert s["available_classifiers"] == []

    r_metrics = client.get("/api/models/metrics")
    assert r_metrics.status_code == 200
    m = r_metrics.json()
    assert m["artifacts_loaded"] is False
    assert m["training_status"] == "NOT_TRAINED"


def test_auth_and_cross_user_isolation(client):
    tok_a = _register_and_login(client, "alice@example.com", "Alice")
    tok_b = _register_and_login(client, "bob@example.com", "Bob")

    me_resp = client.get("/api/auth/me", headers={"Authorization": f"Bearer {tok_a}"})
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == "alice@example.com"

    docx_bytes = _make_docx_bytes("Python, FastAPI, PyTorch, MongoDB, React, Tailwind CSS, 3 years of experience.")
    up_resp = client.post(
        "/api/resumes/upload",
        headers={"Authorization": f"Bearer {tok_a}"},
        files={"file": ("alice_resume.docx", docx_bytes, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    assert up_resp.status_code == 201
    resume_id = up_resp.json()["id"]
    assert "python" in up_resp.json()["extracted_skills"]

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

    batch_fail = client.post(
        "/api/analyze/batch",
        headers=headers,
        json={"resume_ids": [resume_id] * 6, "job_id": job_id},
    )
    assert batch_fail.status_code == 422

    del_a = client.delete(f"/api/analyses/{data['id']}", headers=headers)
    assert del_a.status_code == 204


def test_classify_invalid_selector_422_and_untrained_503(client):
    from app.ml.artifact_manager import artifact_manager

    artifact_manager._reset_state("Model artifacts have not been loaded yet.")
    tok = _register_and_login(client, "mlcheck@example.com")
    headers = {"Authorization": f"Bearer {tok}"}

    bad_sel = client.post(
        "/api/models/classify",
        headers=headers,
        json={
            "text": "Experienced Python FastAPI ML Engineer working with PyTorch and NLP pipelines.",
            "model_name": "invalid_model",
        },
    )
    assert bad_sel.status_code == 422

    untrained = client.post(
        "/api/models/classify",
        headers=headers,
        json={
            "text": "Experienced Python FastAPI ML Engineer working with PyTorch and NLP pipelines.",
            "model_name": "champion",
        },
    )
    assert untrained.status_code == 503


SMOKE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "artifacts_smoke"))


@pytest.mark.skipif(not os.path.exists(os.path.join(SMOKE_DIR, "manifest.json")), reason="Local smoke artifacts not present")
def test_smoke_artifacts_api_endpoints_and_dispatch(client, monkeypatch):
    pytest.importorskip("torch")
    pytest.importorskip("transformers")
    from app.ml.artifact_manager import artifact_manager
    from app.ml.semantic_matcher import semantic_engine

    artifact_manager.load_artifacts(artifacts_dir=SMOKE_DIR)
    try:
        tok = _register_and_login(client, "smokeapi@example.com")
        headers = {"Authorization": f"Bearer {tok}"}

        r_ready = client.get("/ready")
        assert r_ready.status_code == 503  # database_ready=False in mocked TestClient
        ready = r_ready.json()
        assert ready["model_ready"] is True
        assert ready["database_ready"] is False
        assert ready["is_smoke_artifact"] is True
        assert ready["training_status"] == "SMOKE_TEST"

        r_models = client.get("/api/models")
        assert r_models.status_code == 200
        m = r_models.json()
        assert m["training_status"] == "SMOKE_TEST"
        assert m["is_smoke_artifact"] is True
        assert m["champion_models"]["classification"] == "distilbert"
        assert set(m["available_classifiers"]) == {"logreg", "svm", "ann", "rnn", "lstm", "bilstm", "distilbert"}
        assert m["semantic_model"] == semantic_engine.active_semantic_model_name

        r_metrics = client.get("/api/models/metrics")
        assert r_metrics.status_code == 200
        met = r_metrics.json()
        assert met["training_status"] == "SMOKE_TEST"
        assert met["champion_test_metrics"]["classifier_id"] == "distilbert"

        sample_text = "Skills: Python, PyTorch, Hugging Face Transformers, FastAPI, MongoDB, NLP."
        for sel, expected_used in [("champion", "distilbert"), ("logreg", "logreg"), ("svm", "svm"), ("ann", "ann"), ("bilstm", "bilstm")]:
            resp = client.post(
                "/api/models/classify",
                headers=headers,
                json={"text": sample_text, "model_name": sel},
            )
            assert resp.status_code == 200
            body = resp.json()
            assert body["model_used"] == expected_used
            assert body["model_version"] == "1.1.0"
            assert len(body["top_predictions"]) == 3
    finally:
        artifact_manager._reset_state("Model artifacts have not been loaded yet.")


FULL_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "artifacts"))


@pytest.mark.skipif(not os.path.exists(os.path.join(FULL_DIR, "manifest.json")), reason="Full artifacts not present")
def test_full_artifacts_e2e_and_low_confidence(client):
    pytest.importorskip("torch")
    pytest.importorskip("transformers")
    from app.ml.artifact_manager import artifact_manager

    artifact_manager.load_artifacts(artifacts_dir=FULL_DIR)
    try:
        tok = _register_and_login(client, "full_e2e@example.com")
        headers = {"Authorization": f"Bearer {tok}"}

        r_ready = client.get("/ready")
        assert r_ready.status_code == 503  # database_ready=False in mocked TestClient
        ready = r_ready.json()
        assert ready["model_ready"] is True
        assert ready["training_status"] == "COMPLETED"
        assert ready["is_smoke_artifact"] is False
        assert ready["model_version"] == "1.1.0"

        r_models = client.get("/api/models")
        assert r_models.status_code == 200
        m = r_models.json()
        assert m["champion_models"]["classification"] == "distilbert"
        assert m["champion_models"]["semantic_matching"] == "sentence-transformers/all-mpnet-base-v2"

        # Low-confidence validation on the 3 synthetic probes
        probes = [
            "Skills: Python, PyTorch, Hugging Face Transformers, FastAPI, MongoDB, NLP. Experience: Built neural text classifiers and REST APIs for document search.",
            "Skills: React.js, TypeScript, Tailwind CSS, Node.js, Git, CI/CD. Experience: Designed responsive web dashboards and integrated REST API endpoints.",
            "Skills: Financial Accounting, GAAP, Tax Audit, Payroll Reconciliation, Excel. Experience: Prepared quarterly financial statements and led external compliance audits.",
        ]
        for ptxt in probes:
            c_resp = client.post("/api/models/classify", headers=headers, json={"text": ptxt, "model_name": "champion"})
            assert c_resp.status_code == 200
            c_data = c_resp.json()
            assert c_data["model_used"] == "distilbert"
            assert c_data["low_confidence_warning"] is True
            assert len(c_data["top_predictions"]) == 3

        # Full E2E workflow: Upload -> Job -> Analyze -> History -> Delete
        docx_bytes = _make_docx_bytes("Python, PyTorch, FastAPI, MongoDB, React, Git, REST API.")
        up = client.post("/api/resumes/upload", headers=headers, files={"file": ("e2e_full.docx", docx_bytes, "application/octet-stream")})
        assert up.status_code == 201
        up_data = up.json()
        assert up_data["predicted_category"] is not None
        assert len(up_data["top_predictions"]) == 3

        job = client.post(
            "/api/jobs",
            headers=headers,
            json={
                "title": "ML Engineer",
                "description": "Build PyTorch NLP models and FastAPI services.",
                "required_skills": ["Python", "PyTorch", "Angular", "Kubernetes"],
            },
        )
        assert job.status_code == 201

        ana = client.post("/api/analyze", headers=headers, json={"resume_id": up_data["id"], "job_id": job.json()["id"]})
        assert ana.status_code == 201
        a_data = ana.json()
        assert a_data["skill_coverage_percent"] == 50.0
        assert any(r["skill"] == "angular" for r in a_data["related_skills"])
        assert any(ms["skill"] == "kubernetes" for ms in a_data["missing_skills"])

        hist = client.get("/api/analyses", headers=headers)
        assert hist.status_code == 200
        assert hist.json()["total"] >= 1

        assert client.delete(f"/api/analyses/{a_data['id']}", headers=headers).status_code == 204
        assert client.delete(f"/api/jobs/{job.json()['id']}", headers=headers).status_code == 204
        assert client.delete(f"/api/resumes/{up_data['id']}", headers=headers).status_code == 204
    finally:
        artifact_manager._reset_state("Model artifacts have not been loaded yet.")


LIGHTWEIGHT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "artifacts_lightweight"))


@pytest.mark.skipif(not os.path.exists(os.path.join(LIGHTWEIGHT_DIR, "manifest.json")), reason="Lightweight ONNX artifacts not present")
def test_lightweight_profile_api_endpoints_and_503_for_unavailable(client):
    pytest.importorskip("onnxruntime")
    from app.ml.artifact_manager import artifact_manager

    artifact_manager.load_artifacts(artifacts_dir=LIGHTWEIGHT_DIR, profile="lightweight")
    try:
        tok = _register_and_login(client, "lightapi@example.com")
        headers = {"Authorization": f"Bearer {tok}"}

        r_ready_resp = client.get("/ready")
        assert r_ready_resp.status_code == 503  # database_ready=False in mocked TestClient
        r_ready = r_ready_resp.json()
        assert r_ready["model_ready"] is True
        assert r_ready["serving_profile"] == "lightweight"
        assert r_ready["runtime_engine"] == "onnxruntime"
        assert r_ready["quantization_precision"] == "uint8"

        r_models = client.get("/api/models").json()
        assert r_models["serving_profile"] == "lightweight"
        assert r_models["available_classifiers"] == ["distilbert"]
        assert "logreg" in r_models["evaluated_models"]

        # Requesting champion or distilbert succeeds
        ok = client.post(
            "/api/models/classify",
            headers=headers,
            json={"text": "Skills: Python, PyTorch, FastAPI, MongoDB, NLP.", "model_name": "champion"},
        )
        assert ok.status_code == 200
        assert ok.json()["model_used"] == "distilbert_onnx_uint8"

        # Requesting logreg in lightweight profile returns 503 (never silently substitutes)
        unavail = client.post(
            "/api/models/classify",
            headers=headers,
            json={"text": "Skills: Python, PyTorch, FastAPI, MongoDB, NLP.", "model_name": "logreg"},
        )
        assert unavail.status_code == 503
    finally:
        artifact_manager._reset_state("Model artifacts have not been loaded yet.")
