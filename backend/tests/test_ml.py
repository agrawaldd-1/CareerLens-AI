"""Unit tests for NLP preprocessing, skill taxonomy, matching engine, and artifact validation."""

import hashlib
import json
import os
import tempfile

from app.ml.artifact_manager import ArtifactManager
from app.ml.preprocessing import preprocess_for_tfidf, preprocess_for_transformer
from app.ml.semantic_matcher import semantic_engine
from app.ml.skill_taxonomy import extract_hybrid_entities, normalize_skill


def test_preprocessing_preserves_technical_tokens():
    raw = "Experienced in C++, C#, .NET, Node.js, React.js, CI/CD, and AWS. Contact: test@example.com"
    cleaned = preprocess_for_tfidf(raw)
    assert "cplusplus" in cleaned
    assert "csharp" in cleaned
    assert "dotnet" in cleaned
    assert "nodejs" in cleaned
    assert "reactjs" in cleaned
    assert "cicd" in cleaned
    assert "test@example.com" not in cleaned


def test_transformer_preprocessing_redacts_pii():
    raw = "Call 555-123-4567 or email jane.doe@company.org for Python/PyTorch roles."
    cleaned = preprocess_for_transformer(raw)
    assert "[PHONE]" in cleaned
    assert "[EMAIL]" in cleaned
    assert "PyTorch" in cleaned


def test_skill_alias_normalization():
    assert normalize_skill("k8s") == "kubernetes"
    assert normalize_skill("tf2") == "tensorflow"
    assert normalize_skill("React.js") == "react"


def test_related_skills_not_treated_as_exact_match():
    resume_text = "Skills\nReact, JavaScript, FastAPI, MongoDB\nExperience\nBuilt React web apps."
    result = semantic_engine.analyze_match(
        resume_text=resume_text,
        resume_sections={"skills": "React, JavaScript, FastAPI, MongoDB"},
        jd_title="Frontend Engineer",
        jd_description="Looking for Angular and PostgreSQL engineer.",
        jd_required_skills=["Angular", "PostgreSQL"],
        jd_preferred_skills=[],
    )
    matched_names = [m["skill"] for m in result["matched_skills"]]
    related_names = [r["skill"] for r in result["related_skills"]]
    assert "angular" not in matched_names
    assert "angular" in related_names
    assert "postgresql" in related_names


def test_hybrid_entity_extraction():
    text = "B.Tech in CS. 3+ years of experience with Python, PyTorch, and FastAPI."
    ents = extract_hybrid_entities(text)
    assert "python" in ents["skills"]
    assert "pytorch" in ents["skills"]
    assert len(ents["degrees"]) >= 1
    assert len(ents["experience_mentions"]) >= 1


def test_artifact_manager_rejects_checksum_tampering(monkeypatch):
    with tempfile.TemporaryDirectory() as tmpdir:
        dummy_file = os.path.join(tmpdir, "dummy.txt")
        with open(dummy_file, "wb") as f:
            f.write(b"real-content")
        manifest = {
            "model_version": "1.0.0",
            "training_status": "COMPLETED",
            "artifact_checksums": {"dummy.txt": hashlib.sha256(b"tampered").hexdigest()},
        }
        with open(os.path.join(tmpdir, "manifest.json"), "w") as f:
            json.dump(manifest, f)

        from app import config
        monkeypatch.setattr(config.get_settings(), "artifacts_dir", tmpdir)
        mgr = ArtifactManager()
        mgr.load_artifacts()
        assert mgr.artifacts_loaded is False
        assert mgr.manifest_verified is False
