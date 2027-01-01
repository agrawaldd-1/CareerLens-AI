# CareerLens AI — Dataset Research & Verification Report

> **Policy:** Only verified dataset metadata from official sources is reported here. No statistics are fabricated. Exact split counts, duplicate counts, and SHA-256 checksums of downloaded files are computed at runtime inside `notebooks/CareerLens_AI.ipynb`.

## Task A: Resume Classification

### Candidate Comparison
| Criterion | `gauravduttakiit/resume-dataset` | `snehaanbhawal/resume-dataset` |
|---|---|---|
| **Source URL** | https://www.kaggle.com/datasets/gauravduttakiit/resume-dataset | https://www.kaggle.com/datasets/snehaanbhawal/resume-dataset |
| **License** | CC0: Public Domain | CC0: Public Domain |
| **Sample Count** | ~2,400+ resumes | ~2,484 resumes (CSV + PDFs) |
| **Categories** | 24 job categories | 24 job categories |
| **Format** | CSV + PDF folders | `Resume.csv` (`ID`, `Resume_str`, `Resume_html`, `Category`) + PDFs |
| **Colab Compatibility** | High (Kaggle CLI / kagglehub) | High (Kaggle CLI / kagglehub) |

### Selection: `snehaanbhawal/resume-dataset`
- **Reason:** Provides structured `Resume.csv` alongside raw HTML/text, enabling clean EDA, duplicate detection, and PII redaction without brittle PDF extraction errors during training.
- **Categories (24):** HR, Designer, Information-Technology, Teacher, Advocate, Business-Development, Healthcare, Fitness, Agriculture, BPO, Sales, Consultant, Digital-Media, Automobile, Chef, Finance, Apparel, Engineering, Accountant, Construction, Public-Relations, Banking, Arts, Aviation.
- **Known Limitations:** Contains potential PII (names, locations, company names), class imbalance across 24 roles, and noisy HTML/OCR artifacts. Must be deduplicated and PII-redacted before splitting.

---

## Task B: Named Entity Recognition (NER)

- **Evaluated Candidate:** `DataTurks-Engg/Entity-Recognition-In-Resumes-SpaCy` (https://github.com/DataTurks-Engg/Entity-Recognition-In-Resumes-SpaCy)
- **License Finding:** **No explicit open-source license file** exists in the GitHub repository (defaults to All Rights Reserved under copyright law).
- **Entity Categories in Schema:** Name, College Name, Degree, Graduation Year, Years of Experience, Companies worked at, Designation, Skills, Location, Email Address (10 categories).
- **Engineering Decision:** Because the repository lacks a permissive license, we **do not** bundle or commit this dataset in CareerLens AI. Instead:
  1. Our production & notebook NER uses a **documented hybrid approach**: pretrained Hugging Face `dslim/bert-base-NER` (MIT License) for `ORG`, `LOC`, `PER` (for PII redaction), combined with an O*NET-aligned technical skill dictionary + alias normalizer and regex/section-aware extractors for degrees, certifications, and experience expressions.
  2. The Colab notebook also includes an optional, gated BIO-conversion & DistilBERT/BERT token-classification training pipeline that runs **only** if the user supplies their own properly licensed BIO/JSONL dataset.

---

## Task C: General Semantic Similarity

- **Selected Dataset:** `sentence-transformers/stsb`
- **Source URL:** https://huggingface.co/datasets/sentence-transformers/stsb
- **License:** Derived from SemEval STS Benchmark (open for research/educational benchmarking; Hugging Face `sentence-transformers` ecosystem).
- **Download Method:** `datasets.load_dataset("sentence-transformers/stsb")`
- **Schema:** `sentence1` (string), `sentence2` (string), `score` (float in `[0.0, 1.0]`, normalized from `[0, 5]`).
- **Sample Count:** 8,628 pairs (5,749 train / 1,500 validation / 1,379 test).
- **Role in CareerLens AI:** Used strictly for general semantic similarity evaluation (Pearson & Spearman correlation) of SBERT models (`all-MiniLM-L6-v2` vs `all-mpnet-base-v2`), **not** as a substitute for domain-specific resume–JD matching.

---

## Task D: Resume–JD Matching Benchmark

- **Finding:** Publicly available Resume–JD pair datasets with verified human relevance labels and permissive licenses are limited.
- **Engineering Decision:**
  - Created a small, anonymized, manually curated **evaluation-only benchmark** (`scripts/resume_jd_benchmark.json`) with a transparent 4-level relevance rubric:
    - `3` (Strong Fit): Core technical stack, domain experience, and qualifications align directly.
    - `2` (Partial Fit): Significant overlap in foundational skills, missing some specialized requirements.
    - `1` (Tangential): Minimal/transferable overlap only.
    - `0` (Irrelevant): Unrelated domain and skill set.
  - Pretrained `all-MiniLM-L6-v2` / `all-mpnet-base-v2` is retained as the production matching model; we do **not** present synthetic labels as genuine human annotations.

---

## Task E: Occupation & Skills Information

- **Selected Source:** O*NET Database (`https://www.onetcenter.org/database.html`)
- **License:** **Creative Commons Attribution 4.0 International (CC BY 4.0)**
- **Required Attribution:** U.S. Department of Labor, Employment and Training Administration (USDOL/ETA). O*NET® is a registered trademark of USDOL/ETA.
- **Usage:** Used to inform canonical skill categories, alias normalization, and occupation-skill mapping in our deterministic skill taxonomy.
