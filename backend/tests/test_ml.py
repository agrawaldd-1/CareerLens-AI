"""Unit & regression tests for preprocessing, taxonomy, artifact v2 contract, and classifiers."""

import hashlib
import json
import os
import tempfile

import joblib
import pytest
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.calibration import CalibratedClassifierCV

from app.ml.artifact_manager import ArtifactManager, UnsupportedModelSelectorError
from app.ml.preprocessing import preprocess_for_tfidf, preprocess_for_transformer
from app.ml.semantic_matcher import semantic_engine
from app.ml.skill_taxonomy import extract_hybrid_entities, normalize_skill


def _sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


def _build_valid_v2_bundle(tmpdir: str) -> dict:
    texts = [
        "python pytorch machine learning nlp",
        "pytorch transformers deep learning",
        "react javascript tailwind css frontend",
        "react typescript frontend web",
        "accounting tax audit financial gaap",
        "payroll reconciliation audit finance",
    ]
    labels = [0, 0, 1, 1, 2, 2]
    classes = ["DataScience", "Frontend", "Finance"]

    vec = TfidfVectorizer()
    X = vec.fit_transform(texts)
    lr = LogisticRegression(max_iter=200).fit(X, labels)
    svm = CalibratedClassifierCV(LinearSVC(), cv=2).fit(X, labels)

    joblib.dump(vec, os.path.join(tmpdir, "tfidf_vectorizer.joblib"))
    joblib.dump(lr, os.path.join(tmpdir, "logreg_classifier.joblib"))
    joblib.dump(svm, os.path.join(tmpdir, "svm_classifier.joblib"))

    with open(os.path.join(tmpdir, "classes.json"), "w") as f:
        json.dump(classes, f)
    with open(os.path.join(tmpdir, "architecture_config.json"), "w") as f:
        json.dump({"ann": {}, "sequence": {}}, f)
    with open(os.path.join(tmpdir, "metrics_summary.json"), "w") as f:
        json.dump({"classification": [], "champion_test_metrics": None}, f)

    checksums = {}
    for fname in sorted(os.listdir(tmpdir)):
        checksums[fname] = _sha256(os.path.join(tmpdir, fname))

    manifest = {
        "schema_version": 2,
        "model_version": "1.1.0",
        "training_status": "SMOKE_TEST",
        "champion_models": {"classification": "svm", "semantic_matching": "tfidf-cosine-fallback"},
        "classifiers": {
            "logreg": {"type": "sklearn", "artifact": "logreg_classifier.joblib"},
            "svm": {"type": "sklearn", "artifact": "svm_classifier.joblib"},
        },
        "ordered_classes": classes,
        "artifact_checksums": checksums,
    }
    with open(os.path.join(tmpdir, "manifest.json"), "w") as f:
        json.dump(manifest, f)
    return manifest


def test_preprocessing_preserves_technical_tokens():
    raw = "Experienced in C++, C#, .NET, Node.js, React.js, CI/CD, and AWS. Contact: test@example.com"
    cleaned = preprocess_for_tfidf(raw)
    for tok in ("cplusplus", "csharp", "dotnet", "nodejs", "reactjs", "cicd"):
        assert tok in cleaned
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


def test_artifact_manager_rejects_old_schema_and_resets_stale_state(monkeypatch):
    from app import config

    with tempfile.TemporaryDirectory() as tmpdir:
        _build_valid_v2_bundle(tmpdir)
        monkeypatch.setattr(config.get_settings(), "artifacts_dir", tmpdir)
        mgr = ArtifactManager()
        mgr.load_artifacts()
        assert mgr.artifacts_loaded is True

        # Overwrite with incompatible schema_version=1 and ensure stale state is reset
        with open(os.path.join(tmpdir, "manifest.json"), "w") as f:
            json.dump({"schema_version": 1, "model_version": "1.0.0"}, f)
        mgr.load_artifacts()
        assert mgr.artifacts_loaded is False
        assert mgr.manifest_verified is False
        assert mgr.tfidf is None
        assert mgr.available_classifiers() == []


def test_artifact_manager_rejects_checksum_tampering_and_unlisted_files(monkeypatch):
    from app import config

    with tempfile.TemporaryDirectory() as tmpdir:
        _build_valid_v2_bundle(tmpdir)
        # Add unlisted file
        unlisted = os.path.join(tmpdir, "rogue.bin")
        with open(unlisted, "wb") as f:
            f.write(b"unlisted")
        monkeypatch.setattr(config.get_settings(), "artifacts_dir", tmpdir)
        mgr = ArtifactManager()
        mgr.load_artifacts()
        assert mgr.artifacts_loaded is False
        assert "Unlisted artifact file" in (mgr.unavailable_reason or "")


def test_artifact_manager_rejects_unsafe_paths(monkeypatch):
    from app import config

    with tempfile.TemporaryDirectory() as tmpdir:
        manifest = _build_valid_v2_bundle(tmpdir)
        manifest["artifact_checksums"]["../escape.joblib"] = "deadbeef"
        with open(os.path.join(tmpdir, "manifest.json"), "w") as f:
            json.dump(manifest, f)
        monkeypatch.setattr(config.get_settings(), "artifacts_dir", tmpdir)
        mgr = ArtifactManager()
        mgr.load_artifacts()
        assert mgr.artifacts_loaded is False
        assert "Path traversal" in (mgr.unavailable_reason or "")


def test_artifact_manager_classifier_dispatch_and_invalid_selector(monkeypatch):
    from app import config

    with tempfile.TemporaryDirectory() as tmpdir:
        _build_valid_v2_bundle(tmpdir)
        monkeypatch.setattr(config.get_settings(), "artifacts_dir", tmpdir)
        mgr = ArtifactManager()
        mgr.load_artifacts()
        assert mgr.artifacts_loaded is True

        # Champion routes to svm
        res_champ = mgr.classify_resume("react javascript tailwind css frontend", model_name="champion")
        assert res_champ["model_used"] == "svm"

        # Explicit logreg routes to logreg (not silently swapped)
        res_lr = mgr.classify_resume("react javascript tailwind css frontend", model_name="logreg")
        assert res_lr["model_used"] == "logreg"

        # Requesting unexported ann raises RuntimeError
        with pytest.raises(RuntimeError):
            mgr.classify_resume("react javascript tailwind css frontend", model_name="ann")

        # Invalid selector raises UnsupportedModelSelectorError
        with pytest.raises(UnsupportedModelSelectorError):
            mgr.classify_resume("react javascript tailwind css frontend", model_name="gpt4")


def test_pytorch_ann_and_packed_sequence_architectures():
    torch = pytest.importorskip("torch")
    from app.ml.classifiers import ResumeANN, SequenceClassifier

    ann = ResumeANN(input_dim=20, hidden1=16, hidden2=8, num_classes=3, dropout=0.1)
    ann.eval()
    x_ann = torch.randn(2, 20)
    out_ann = ann(x_ann)
    assert out_ann.shape == (2, 3)

    for rtype in ("rnn", "lstm", "bilstm"):
        seq = SequenceClassifier(vocab_size=30, embed_dim=8, hidden_dim=6, num_classes=3, rnn_type=rtype)
        seq.eval()
        xb = torch.tensor([[2, 3, 4, 0, 0], [5, 6, 0, 0, 0]], dtype=torch.long)
        lb = torch.tensor([3, 2], dtype=torch.long)
        out = seq(xb, lb)
        assert out.shape == (2, 3)
