# CareerLens AI — MongoDB Atlas Database Schema

Database connectivity uses **PyMongo Async (`pymongo.AsyncMongoClient`)**.

## Collections & Indexes

1. **`users`**: `_id`, `name`, `email` (unique index), `password_hash` (bcrypt), `created_at`.
2. **`resumes`**: `_id`, `owner_id`, `filename`, `file_type`, `extracted_text`, `sections`, `extracted_skills`, `entities`, `predicted_category`, `classification_confidence`, `low_confidence_warning`, `model_version`, `created_at`. Index: `(owner_id, created_at DESC)`.
3. **`job_descriptions`**: `_id`, `owner_id`, `title`, `description`, `required_skills`, `preferred_skills`, `responsibilities`, `qualifications`, `created_at`. Index: `(owner_id, created_at DESC)`.
4. **`analyses`**: `_id`, `owner_id`, `resume_id`, `resume_filename`, `jd_id`, `jd_title`, `overall_compatibility_score`, `section_scores`, `skill_coverage_percent`, `matched_skills`, `missing_skills`, `related_skills`, `evidence_snippets`, `recommendations`, `gemini_explanation`, `model_versions`, `created_at`. Index: `(owner_id, created_at DESC)`.
5. **`recommendations`**: `_id`, `owner_id`, `analysis_id`, `type`, `text`, `supporting_evidence`, `created_at`. Index: `(owner_id, analysis_id)`.
6. **`embeddings`**: `_id`, `owner_id`, `source_doc_id`, `embedding_model`, `model_version`, `vector_dimensions`, `embedding_vector`. Index: `(owner_id, source_doc_id)`.
7. **`model_metrics`**: `_id`, `model_version`, `model_name`, `task_type`, `evaluation_metrics`, `artifact_metadata`. Index: `(model_version, task_type)`.
