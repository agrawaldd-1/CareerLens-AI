"""Artifact loading, SHA-256 verification, and trained model inference."""

import hashlib
import json
import logging
import os
from typing import Any, Dict, List, Optional

import joblib
import numpy as np

from app.config import get_settings
from app.ml.preprocessing import preprocess_for_tfidf

logger = logging.getLogger(__name__)


def compute_sha256(filepath: str) -> str:
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


class ArtifactManager:
    """Loads and verifies Colab-exported artifacts once at startup."""

    def __init__(self) -> None:
        self.artifacts_loaded: bool = False
        self.manifest_verified: bool = False
        self.manifest: Dict[str, Any] = {}
        self.unavailable_reason: Optional[str] = "Model artifacts have not been loaded yet."
        self.tfidf: Any = None
        self.logreg: Any = None
        self.label_encoder: Any = None
        self.metrics_summary: Dict[str, Any] = {}
        self.matching_config: Dict[str, Any] = {
            "weights": {
                "skills": 0.40,
                "semantic": 0.25,
                "projects_responsibilities": 0.15,
                "experience": 0.10,
                "education": 0.10,
            }
        }

    def load_artifacts(self) -> None:
        settings = get_settings()
        base_dir = os.path.abspath(settings.artifacts_dir)
        manifest_path = os.path.join(base_dir, "manifest.json")

        if not os.path.exists(manifest_path):
            self.artifacts_loaded = False
            self.manifest_verified = False
            self.unavailable_reason = (
                f"Trained model manifest not found at {manifest_path}. "
                "Run notebooks/CareerLens_AI.ipynb in Google Colab and extract careerlens_artifacts.zip into backend/artifacts/."
            )
            logger.warning(self.unavailable_reason)
            return

        try:
            with open(manifest_path, "r", encoding="utf-8") as f:
                self.manifest = json.load(f)

            checksums = self.manifest.get("artifact_checksums", {})
            for rel_path, expected_hash in checksums.items():
                full_path = os.path.join(base_dir, rel_path)
                if not os.path.exists(full_path):
                    raise FileNotFoundError(f"Missing artifact file listed in manifest: {rel_path}")
                actual_hash = compute_sha256(full_path)
                if actual_hash != expected_hash:
                    raise ValueError(f"SHA-256 checksum mismatch for {rel_path}")

            self.manifest_verified = True

            tfidf_path = os.path.join(base_dir, "tfidf_vectorizer.joblib")
            logreg_path = os.path.join(base_dir, "logreg_classifier.joblib")
            le_path = os.path.join(base_dir, "label_encoder.joblib")

            if os.path.exists(tfidf_path) and os.path.exists(logreg_path) and os.path.exists(le_path):
                self.tfidf = joblib.load(tfidf_path)
                self.logreg = joblib.load(logreg_path)
                self.label_encoder = joblib.load(le_path)

            metrics_path = os.path.join(base_dir, "metrics_summary.json")
            if os.path.exists(metrics_path):
                with open(metrics_path, "r", encoding="utf-8") as f:
                    self.metrics_summary = json.load(f)

            cfg_path = os.path.join(base_dir, "matching_config.json")
            if os.path.exists(cfg_path):
                with open(cfg_path, "r", encoding="utf-8") as f:
                    self.matching_config = json.load(f)

            self.artifacts_loaded = True
            self.unavailable_reason = None
            logger.info("Verified and loaded CareerLens AI artifacts (version=%s).", self.manifest.get("model_version"))
        except Exception as exc:
            self.artifacts_loaded = False
            self.manifest_verified = False
            self.unavailable_reason = f"Artifact verification/loading failed: {exc}"
            logger.error(self.unavailable_reason)

    @property
    def model_version(self) -> str:
        return str(self.manifest.get("model_version", "untrained"))

    def available_classifiers(self) -> List[str]:
        if not self.artifacts_loaded:
            return []
        avail = []
        if self.logreg is not None:
            avail.append("logreg")
        return avail

    def classify_resume(self, text: str, model_name: str = "champion") -> Dict[str, Any]:
        """Classify resume text using verified trained artifacts. Raises RuntimeError if unavailable."""
        if not self.artifacts_loaded or self.tfidf is None or self.logreg is None or self.label_encoder is None:
            raise RuntimeError(self.unavailable_reason or "Trained classification artifacts are unavailable.")

        cleaned = preprocess_for_tfidf(text)
        vec = self.tfidf.transform([cleaned])
        probs = self.logreg.predict_proba(vec)[0]
        top_indices = np.argsort(-probs)[:3]
        classes = self.label_encoder.classes_

        top_preds = [
            {"category": str(classes[i]), "confidence": round(float(probs[i]), 4)}
            for i in top_indices
        ]
        best = top_preds[0]
        return {
            "predicted_category": best["category"],
            "confidence": best["confidence"],
            "low_confidence_warning": best["confidence"] < 0.35,
            "top_predictions": top_preds,
            "model_used": "TF-IDF + LogisticRegression" if model_name in ("champion", "logreg") else model_name,
            "model_version": self.model_version,
        }


artifact_manager = ArtifactManager()
