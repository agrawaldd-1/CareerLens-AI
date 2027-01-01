"""Hybrid Resume-JD matching engine, tokenizer-aware chunking, and deterministic recommendations."""

import hashlib
import logging
from typing import Any, Dict, List

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.config import get_settings
from app.ml.artifact_manager import artifact_manager
from app.ml.skill_taxonomy import (
    extract_known_skills,
    find_skill_evidence,
    get_related_skills,
    normalize_skill,
)

logger = logging.getLogger(__name__)

DEFAULT_SBERT_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


class SemanticMatchingEngine:
    """Manages verified SBERT champion (when enabled) or TF-IDF cosine fallback + hybrid scoring."""

    def __init__(self) -> None:
        self._sbert_model: Any = None
        self._sbert_name: str = DEFAULT_SBERT_MODEL
        self._embedding_cache: Dict[str, np.ndarray] = {}

    def resolve_configured_sbert_name(self) -> str:
        """Resolve SBERT champion from matching_config and cross-check against manifest."""
        if not artifact_manager.artifacts_loaded:
            return DEFAULT_SBERT_MODEL
        cfg_model = artifact_manager.matching_config.get("sbert_model")
        manifest_model = artifact_manager.manifest.get("champion_models", {}).get("semantic_matching")
        if cfg_model and manifest_model and cfg_model != manifest_model:
            logger.warning(
                "matching_config sbert_model (%s) differs from manifest semantic_matching (%s); using manifest champion.",
                cfg_model,
                manifest_model,
            )
            return manifest_model
        return manifest_model or cfg_model or DEFAULT_SBERT_MODEL

    def load_sbert_if_enabled(self) -> None:
        settings = get_settings()
        target_name = self.resolve_configured_sbert_name()

        if not settings.load_pretrained_sbert:
            self._sbert_model = None
            self._embedding_cache.clear()
            logger.info("LOAD_PRETRAINED_SBERT=false; using lightweight TF-IDF semantic fallback.")
            return

        if self._sbert_model is not None and self._sbert_name == target_name:
            return

        # Reset stale model and embedding cache before switching
        self._sbert_model = None
        self._embedding_cache.clear()
        self._sbert_name = target_name

        try:
            from sentence_transformers import SentenceTransformer

            self._sbert_model = SentenceTransformer(target_name)
            logger.info("Loaded pretrained SBERT champion: %s (not domain fine-tuned).", target_name)
        except Exception as exc:
            logger.warning("Could not load SBERT (%s); falling back to TF-IDF cosine similarity.", exc)
            self._sbert_model = None

    @property
    def active_semantic_model_name(self) -> str:
        return self._sbert_name if self._sbert_model is not None else "tfidf-cosine-fallback"

    def chunk_text_token_aware(self, text: str, max_tokens: int = 256) -> List[str]:
        """Split text using the SBERT tokenizer when loaded, else bounded word chunks."""
        if not text.strip():
            return [""]
        if self._sbert_model is not None and hasattr(self._sbert_model, "tokenizer"):
            tok = self._sbert_model.tokenizer
            ids = tok.encode(text, add_special_tokens=False)
            if len(ids) <= max_tokens:
                return [text]
            chunks = []
            for start in range(0, len(ids), max_tokens):
                chunk_ids = ids[start:start + max_tokens]
                chunks.append(tok.decode(chunk_ids, skip_special_tokens=True))
            return chunks
        words = text.split()
        if len(words) <= max_tokens:
            return [text]
        return [" ".join(words[i:i + max_tokens]) for i in range(0, len(words), max_tokens)]

    def _encode_cached(self, text: str) -> np.ndarray:
        key = hashlib.sha256(f"{self._sbert_name}:{text}".encode("utf-8")).hexdigest()
        if key not in self._embedding_cache:
            if len(self._embedding_cache) > 500:
                self._embedding_cache.clear()
            emb = self._sbert_model.encode([text], normalize_embeddings=True)[0]
            self._embedding_cache[key] = emb
        return self._embedding_cache[key]

    def compute_text_similarity(self, text_a: str, text_b: str) -> float:
        """Compute normalized cosine similarity in [0.0, 1.0]."""
        if not text_a.strip() or not text_b.strip():
            return 0.0
        if self._sbert_model is not None:
            chunks_a = self.chunk_text_token_aware(text_a)
            chunks_b = self.chunk_text_token_aware(text_b)
            embs_a = np.array([self._encode_cached(c) for c in chunks_a])
            embs_b = np.array([self._encode_cached(c) for c in chunks_b])
            sim_matrix = cosine_similarity(embs_b, embs_a)
            best_per_b = sim_matrix.max(axis=1)
            return float(np.clip(best_per_b.mean(), 0.0, 1.0))

        vec = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
        try:
            mat = vec.fit_transform([text_a, text_b])
            sim = float(cosine_similarity(mat[0:1], mat[1:2])[0][0])
            return float(np.clip(sim, 0.0, 1.0))
        except ValueError:
            return 0.0

    def analyze_match(
        self,
        resume_text: str,
        resume_sections: Dict[str, str],
        jd_title: str,
        jd_description: str,
        jd_required_skills: List[str],
        jd_preferred_skills: List[str],
        jd_responsibilities: str = "",
        jd_qualifications: str = "",
    ) -> Dict[str, Any]:
        """Execute hybrid Resume-JD matching & skill gap analysis.

        Confirmed skill coverage counts exact matches and verified aliases only.
        Semantic-only matches are placed in related_skills (related_unverified).
        """
        resume_skills = set(extract_known_skills(resume_text))
        req_norm = [normalize_skill(s) for s in jd_required_skills if s.strip()]
        if not req_norm:
            req_norm = extract_known_skills(jd_description)
        pref_norm = [normalize_skill(s) for s in jd_preferred_skills if s.strip()]

        matched_skills: List[Dict[str, Any]] = []
        missing_skills: List[Dict[str, Any]] = []
        related_skills: List[Dict[str, Any]] = []
        evidence_snippets: List[str] = []

        all_target_skills = list(dict.fromkeys(req_norm + pref_norm))
        for sk in all_target_skills:
            found, snippet, alias_used = find_skill_evidence(resume_text, sk)
            if found:
                matched_skills.append({
                    "skill": sk,
                    "status": "exact_match",
                    "similarity": 1.0,
                    "evidence_snippet": snippet,
                    "matched_alias": alias_used,
                })
                if snippet and snippet not in evidence_snippets:
                    evidence_snippets.append(snippet)
                continue

            rels = get_related_skills(sk) & resume_skills
            if rels:
                rel_str = ", ".join(sorted(rels))
                related_skills.append({
                    "skill": sk,
                    "status": "related_unverified",
                    "similarity": 0.55,
                    "evidence_snippet": f"Related technology present in resume: {rel_str} (does not verify {sk}).",
                    "matched_alias": rel_str,
                })
                continue

            skills_sec = resume_sections.get("skills", resume_text[:1000])
            sem_sim = self.compute_text_similarity(skills_sec, sk)
            if sem_sim >= 0.65:
                related_skills.append({
                    "skill": sk,
                    "status": "related_unverified",
                    "similarity": round(sem_sim, 3),
                    "evidence_snippet": f"Semantic-only similarity in skills section (similarity={sem_sim:.2f}; unverified).",
                    "matched_alias": None,
                })
            else:
                missing_skills.append({
                    "skill": sk,
                    "status": "missing",
                    "similarity": round(sem_sim, 3),
                    "evidence_snippet": None,
                    "matched_alias": None,
                })

        total_target = len(all_target_skills)
        # Confirmed skill coverage uses exact matches and verified aliases only
        skill_coverage = (len(matched_skills) / total_target * 100.0) if total_target > 0 else 0.0

        sem_doc = self.compute_text_similarity(resume_text, jd_description)
        sem_resp = self.compute_text_similarity(
            resume_sections.get("experience", "") + "\n" + resume_sections.get("projects", ""),
            jd_responsibilities or jd_description,
        )
        sem_exp = self.compute_text_similarity(
            resume_sections.get("experience", resume_text),
            jd_description,
        )
        sem_edu = self.compute_text_similarity(
            resume_sections.get("education", "") + "\n" + resume_sections.get("certifications", ""),
            jd_qualifications or jd_description,
        )

        weights = artifact_manager.matching_config.get("weights", {
            "skills": 0.40,
            "semantic": 0.25,
            "projects_responsibilities": 0.15,
            "experience": 0.10,
            "education": 0.10,
        })

        overall = (
            weights.get("skills", 0.40) * (skill_coverage / 100.0)
            + weights.get("semantic", 0.25) * sem_doc
            + weights.get("projects_responsibilities", 0.15) * sem_resp
            + weights.get("experience", 0.10) * sem_exp
            + weights.get("education", 0.10) * sem_edu
        ) * 100.0

        section_scores = {
            "skills_alignment": round(skill_coverage, 2),
            "semantic_relevance": round(sem_doc * 100.0, 2),
            "projects_responsibilities": round(sem_resp * 100.0, 2),
            "experience_evidence": round(sem_exp * 100.0, 2),
            "education_qualifications": round(sem_edu * 100.0, 2),
        }

        recommendations = self._generate_deterministic_recommendations(
            resume_sections=resume_sections,
            missing_skills=missing_skills,
            related_skills=related_skills,
            jd_title=jd_title,
        )

        return {
            "overall_compatibility_score": round(float(np.clip(overall, 0.0, 100.0)), 2),
            "section_scores": section_scores,
            "skill_coverage_percent": round(skill_coverage, 2),
            "matched_skills": matched_skills,
            "missing_skills": missing_skills,
            "related_skills": related_skills,
            "evidence_snippets": evidence_snippets[:8],
            "recommendations": recommendations,
            "model_versions": {
                "classifier": artifact_manager.model_version,
                "semantic_matcher": self.active_semantic_model_name,
            },
        }

    def _generate_deterministic_recommendations(
        self,
        resume_sections: Dict[str, str],
        missing_skills: List[Dict[str, Any]],
        related_skills: List[Dict[str, Any]],
        jd_title: str,
    ) -> List[Dict[str, str]]:
        recs: List[Dict[str, str]] = []
        if missing_skills:
            top_missing = ", ".join(m["skill"] for m in missing_skills[:5])
            recs.append({
                "type": "skill_gap",
                "text": (
                    f"Consider building verified projects or coursework demonstrating: {top_missing}. "
                    "Only add skills to your resume that you genuinely possess."
                ),
                "supporting_evidence": f"Missing from resume relative to '{jd_title}' requirements.",
            })
        if related_skills:
            rel_list = ", ".join(r["skill"] for r in related_skills[:4])
            recs.append({
                "type": "related_skill_clarification",
                "text": (
                    f"You have related or unverified evidence for ({rel_list}). "
                    "If you have used these target tools directly, state them explicitly; otherwise highlight transferable concepts."
                ),
                "supporting_evidence": related_skills[0].get("evidence_snippet", ""),
            })
        if "projects" not in resume_sections and "experience" not in resume_sections:
            recs.append({
                "type": "ats_formatting",
                "text": "Use clear standard headings such as 'Experience', 'Projects', 'Skills', and 'Education' so parsers and ATS systems segment your resume accurately.",
                "supporting_evidence": "Standard section headings were not clearly detected.",
            })
        if not recs:
            recs.append({
                "type": "resume_polish",
                "text": "Your resume aligns well with the listed skills. Quantify project outcomes (latency, accuracy, user impact) where truthful and applicable.",
                "supporting_evidence": "High skill coverage observed across extracted sections.",
            })
        return recs


semantic_engine = SemanticMatchingEngine()
