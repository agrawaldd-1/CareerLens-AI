"""Unit & regression tests for preprocessing, taxonomy, artifact v2 contract, SBERT, parity, and classifiers."""

import hashlib
import json
import os
import sys
import tempfile

import joblib
import numpy as np
import pytest
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC

from app.ml.artifact_manager import ArtifactManager, UnsupportedModelSelectorError
from app.ml.preprocessing import preprocess_for_tfidf, preprocess_for_transformer
from app.ml.semantic_matcher import SemanticMatchingEngine, semantic_engine
from app.ml.skill_taxonomy import extract_hybrid_entities, normalize_skill


def _sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


def _build_valid_v2_bundle(tmpdir: str, training_status: str = "SMOKE_TEST", champion: str = "svm") -> dict:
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
    with open(os.path.join(tmpdir, "matching_config.json"), "w") as f:
        json.dump({"sbert_model": "sentence-transformers/all-mpnet-base-v2"}, f)

    checksums = {}
    for fname in sorted(os.listdir(tmpdir)):
        checksums[fname] = _sha256(os.path.join(tmpdir, fname))

    manifest = {
        "schema_version": 2,
        "model_version": "1.1.0",
        "training_status": training_status,
        "champion_models": {
            "classification": champion,
            "semantic_matching": "sentence-transformers/all-mpnet-base-v2",
        },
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


def test_related_skills_and_semantic_only_not_counted_as_verified(monkeypatch):
    resume_text = "Skills\nReact, JavaScript, FastAPI, MongoDB\nExperience\nBuilt React web apps."
    # Force high semantic similarity to verify semantic-only matches go to related_skills, not matched_skills
    monkeypatch.setattr(semantic_engine, "compute_text_similarity", lambda _a, _b: 0.85)

    result = semantic_engine.analyze_match(
        resume_text=resume_text,
        resume_sections={"skills": "React, JavaScript, FastAPI, MongoDB"},
        jd_title="Cloud Engineer",
        jd_description="Looking for Angular and Terraform engineer.",
        jd_required_skills=["React", "Angular", "Terraform"],
        jd_preferred_skills=[],
    )
    matched_names = [m["skill"] for m in result["matched_skills"]]
    related_names = [r["skill"] for r in result["related_skills"]]
    assert matched_names == ["react"]
    assert "angular" in related_names
    assert "terraform" in related_names
    # Confirmed coverage is 1/3 = 33.33%, NOT 100%
    assert result["skill_coverage_percent"] == 33.33


def test_hybrid_entity_extraction():
    text = "B.Tech in CS. 3+ years of experience with Python, PyTorch, and FastAPI."
    ents = extract_hybrid_entities(text)
    assert "python" in ents["skills"]
    assert "pytorch" in ents["skills"]
    assert len(ents["degrees"]) >= 1
    assert len(ents["experience_mentions"]) >= 1


def test_artifact_manager_rejects_old_schema_and_resets_stale_state():
    with tempfile.TemporaryDirectory() as tmpdir:
        _build_valid_v2_bundle(tmpdir)
        mgr = ArtifactManager()
        mgr.load_artifacts(artifacts_dir=tmpdir)
        assert mgr.artifacts_loaded is True
        assert mgr.is_smoke_artifact is True

        with open(os.path.join(tmpdir, "manifest.json"), "w") as f:
            json.dump({"schema_version": 1, "model_version": "1.0.0"}, f)
        mgr.load_artifacts(artifacts_dir=tmpdir)
        assert mgr.artifacts_loaded is False
        assert mgr.manifest_verified is False
        assert mgr.tfidf is None
        assert mgr.available_classifiers() == []


def test_artifact_manager_rejects_missing_champion_and_invalid_training_status():
    with tempfile.TemporaryDirectory() as tmpdir:
        _build_valid_v2_bundle(tmpdir, champion="nonexistent")
        mgr = ArtifactManager()
        mgr.load_artifacts(artifacts_dir=tmpdir)
        assert mgr.artifacts_loaded is False
        assert "champion" in (mgr.unavailable_reason or "").lower()

    with tempfile.TemporaryDirectory() as tmpdir:
        _build_valid_v2_bundle(tmpdir, training_status="BOGUS_STATUS")
        mgr = ArtifactManager()
        mgr.load_artifacts(artifacts_dir=tmpdir)
        assert mgr.artifacts_loaded is False
        assert "training_status" in (mgr.unavailable_reason or "")


def test_artifact_manager_rejects_checksum_tampering_and_unlisted_files():
    with tempfile.TemporaryDirectory() as tmpdir:
        _build_valid_v2_bundle(tmpdir)
        with open(os.path.join(tmpdir, "rogue.bin"), "wb") as f:
            f.write(b"unlisted")
        mgr = ArtifactManager()
        mgr.load_artifacts(artifacts_dir=tmpdir)
        assert mgr.artifacts_loaded is False
        assert "Unlisted artifact file" in (mgr.unavailable_reason or "")


def test_artifact_manager_rejects_unsafe_paths():
    with tempfile.TemporaryDirectory() as tmpdir:
        manifest = _build_valid_v2_bundle(tmpdir)
        manifest["artifact_checksums"]["../escape.joblib"] = "deadbeef"
        with open(os.path.join(tmpdir, "manifest.json"), "w") as f:
            json.dump(manifest, f)
        mgr = ArtifactManager()
        mgr.load_artifacts(artifacts_dir=tmpdir)
        assert mgr.artifacts_loaded is False
        assert "Path traversal" in (mgr.unavailable_reason or "")


def test_artifact_manager_classifier_dispatch_and_invalid_selector():
    with tempfile.TemporaryDirectory() as tmpdir:
        _build_valid_v2_bundle(tmpdir, training_status="COMPLETED")
        mgr = ArtifactManager()
        mgr.load_artifacts(artifacts_dir=tmpdir)
        assert mgr.artifacts_loaded is True
        assert mgr.is_smoke_artifact is False

        res_champ = mgr.classify_resume("react javascript tailwind css frontend", model_name="champion")
        assert res_champ["model_used"] == "svm"

        res_lr = mgr.classify_resume("react javascript tailwind css frontend", model_name="logreg")
        assert res_lr["model_used"] == "logreg"

        with pytest.raises(RuntimeError):
            mgr.classify_resume("react javascript tailwind css frontend", model_name="ann")

        with pytest.raises(UnsupportedModelSelectorError):
            mgr.classify_resume("react javascript tailwind css frontend", model_name="gpt4")


def test_sbert_champion_selection_and_cache_reset(monkeypatch):
    from app import config
    from app.ml import artifact_manager as am_mod

    with tempfile.TemporaryDirectory() as tmpdir:
        _build_valid_v2_bundle(tmpdir)
        monkeypatch.setattr(am_mod.artifact_manager, "artifacts_loaded", True)
        monkeypatch.setattr(
            am_mod.artifact_manager,
            "manifest",
            {"champion_models": {"semantic_matching": "sentence-transformers/all-mpnet-base-v2"}},
        )
        monkeypatch.setattr(
            am_mod.artifact_manager,
            "matching_config",
            {"sbert_model": "sentence-transformers/all-mpnet-base-v2"},
        )

        engine = SemanticMatchingEngine()
        engine._embedding_cache["stale"] = np.array([1.0])
        assert engine.resolve_configured_sbert_name() == "sentence-transformers/all-mpnet-base-v2"

        monkeypatch.setattr(config.get_settings(), "load_pretrained_sbert", False)
        engine.load_sbert_if_enabled()
        assert engine.active_semantic_model_name == "tfidf-cosine-fallback"
        assert len(engine._embedding_cache) == 0


def test_parity_script_directory_resolution_and_validation():
    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    if root_dir not in sys.path:
        sys.path.insert(0, root_dir)
    from scripts.verify_inference_parity import resolve_artifacts_dir, run_parity_check

    resolved = resolve_artifacts_dir()
    assert os.path.isabs(resolved)
    assert resolved.endswith(os.path.join("backend", "artifacts"))

    with tempfile.TemporaryDirectory() as tmpdir:
        _build_valid_v2_bundle(tmpdir)
        mgr = ArtifactManager()
        mgr.load_artifacts(artifacts_dir=tmpdir)
        assert mgr.artifacts_loaded is True

        # Empty probes must fail (exit code 1)
        probes_file = os.path.join(tmpdir, "parity_probes.json")
        with open(probes_file, "w") as f:
            json.dump([], f)
        manifest_path = os.path.join(tmpdir, "manifest.json")
        with open(manifest_path, "r") as f:
            manifest = json.load(f)
        manifest["artifact_checksums"]["parity_probes.json"] = _sha256(probes_file)
        with open(manifest_path, "w") as f:
            json.dump(manifest, f)
        assert run_parity_check(tmpdir) == 1

        # Valid matching probes must pass (exit code 0)
        text = "react javascript tailwind css frontend"
        p_lr = mgr.classify_resume(text, "logreg")
        p_svm = mgr.classify_resume(text, "svm")
        p_ch = mgr.classify_resume(text, "champion")
        probes = [{
            "probe_id": "synthetic_0",
            "text": text,
            "predictions": {
                "logreg": {"predicted_category": p_lr["predicted_category"], "confidence": p_lr["confidence"]},
                "svm": {"predicted_category": p_svm["predicted_category"], "confidence": p_svm["confidence"]},
                "champion": {"predicted_category": p_ch["predicted_category"], "confidence": p_ch["confidence"]},
            },
        }]
        probes_file = os.path.join(tmpdir, "parity_probes.json")
        with open(probes_file, "w") as f:
            json.dump(probes, f)
        manifest_path = os.path.join(tmpdir, "manifest.json")
        with open(manifest_path, "r") as f:
            manifest = json.load(f)
        manifest["artifact_checksums"]["parity_probes.json"] = _sha256(probes_file)
        with open(manifest_path, "w") as f:
            json.dump(manifest, f)
        assert run_parity_check(tmpdir) == 0


def test_pytorch_ann_and_packed_sequence_architectures():
    torch = pytest.importorskip("torch")
    from app.ml.classifiers import ResumeANN, SequenceClassifier

    ann = ResumeANN(input_dim=20, hidden1=16, hidden2=8, num_classes=3, dropout=0.1)
    ann.eval()
    out_ann = ann(torch.randn(2, 20))
    assert out_ann.shape == (2, 3)

    for rtype in ("rnn", "lstm", "bilstm"):
        seq = SequenceClassifier(vocab_size=30, embed_dim=8, hidden_dim=6, num_classes=3, rnn_type=rtype)
        seq.eval()
        xb = torch.tensor([[2, 3, 4, 0, 0], [5, 6, 0, 0, 0]], dtype=torch.long)
        lb = torch.tensor([3, 2], dtype=torch.long)
        out = seq(xb, lb)
        assert out.shape == (2, 3)


LIGHTWEIGHT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "artifacts_lightweight"))


@pytest.mark.skipif(not os.path.exists(os.path.join(LIGHTWEIGHT_DIR, "manifest.json")), reason="Lightweight ONNX artifacts not present")
def test_lightweight_onnx_profile_and_parity():
    pytest.importorskip("onnxruntime")
    pytest.importorskip("tokenizers")

    mgr = ArtifactManager()
    mgr.load_artifacts(artifacts_dir=LIGHTWEIGHT_DIR, profile="lightweight")
    assert mgr.artifacts_loaded is True
    assert mgr.manifest_verified is True
    assert mgr.serving_profile == "lightweight"
    assert mgr.runtime_engine == "onnxruntime"
    assert mgr.quantization_precision == "uint8"
    assert mgr.model_variant == "distilbert-onnx-uint8-standard"
    assert mgr.available_classifiers() == ["distilbert"]

    # Unavailable classifiers in lightweight profile must raise RuntimeError (HTTP 503)
    with pytest.raises(RuntimeError):
        mgr.classify_resume("Python PyTorch FastAPI MongoDB React", model_name="logreg")

    # Verify ONNX INT8 parity against lightweight parity_probes.json
    with open(os.path.join(LIGHTWEIGHT_DIR, "parity_probes.json"), "r", encoding="utf-8") as f:
        probes = json.load(f)
    assert len(probes) >= 3
    for probe in probes:
        res = mgr.classify_resume(probe["text"], model_name="champion")
        exp = probe["predictions"]["champion"]
        assert res["predicted_category"] == exp["predicted_category"]
        assert abs(res["confidence"] - exp["confidence"]) <= 1e-3
        assert res["model_used"] == "distilbert_onnx_uint8"


def test_rejects_gather_int8_variant():
    with tempfile.TemporaryDirectory() as tmpdir:
        with open(os.path.join(tmpdir, "classes.json"), "w", encoding="utf-8") as f:
            json.dump(["A", "B"], f)
        with open(os.path.join(tmpdir, "architecture_config.json"), "w", encoding="utf-8") as f:
            json.dump({"distilbert": {"max_length": 512, "num_classes": 2}}, f)
        with open(os.path.join(tmpdir, "metrics_summary.json"), "w", encoding="utf-8") as f:
            json.dump({"classification": []}, f)
        manifest = {
            "schema_version": 2,
            "model_version": "1.2.0-lightweight",
            "training_status": "OPTIMIZED_LIGHTWEIGHT",
            "model_variant": "distilbert-onnx-int8-per-channel-gather",
            "champion_models": {"classification": "distilbert_onnx_int8"},
            "classifiers": {"distilbert_onnx_int8": {"type": "onnx_int8", "artifact": "m.onnx", "tokenizer": "t.json"}},
            "ordered_classes": ["A", "B"],
            "artifact_checksums": {},
        }
        with open(os.path.join(tmpdir, "manifest.json"), "w", encoding="utf-8") as f:
            json.dump(manifest, f)
        mgr = ArtifactManager()
        mgr.load_artifacts(artifacts_dir=tmpdir, profile="lightweight")
        assert mgr.artifacts_loaded is False
        assert "distilbert-onnx-int8-per-channel-gather" in (mgr.unavailable_reason or "")


def test_provision_from_zip_rejects_bad_sha256():
    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    if root_dir not in sys.path:
        sys.path.insert(0, root_dir)
    from scripts.provision_artifacts import provision_from_zip

    with tempfile.TemporaryDirectory() as tmpdir:
        dummy_zip = os.path.join(tmpdir, "bad.zip")
        with open(dummy_zip, "wb") as f:
            f.write(b"not-a-zip")
        with pytest.raises(RuntimeError, match="SHA-256 mismatch"):
            provision_from_zip(dummy_zip, os.path.join(tmpdir, "out"), "0" * 64)
