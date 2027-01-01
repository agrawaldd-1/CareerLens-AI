# CareerLens AI — Model Card

## Intended Use
- **Primary Use:** Assist job seekers and students in understanding how their resume aligns with a job description, identifying skill gaps, and improving resume clarity.
- **Out-of-Scope / Prohibited Use:** Automated hiring, candidate rejection, predicting hiring probability, or evaluating protected attributes.

## Ethical Considerations
- No sensitive attributes (age, gender, race, religion, disability, photos, nationality) are used in feature extraction or scoring.
- PII (emails, phone numbers, URLs) is masked prior to training and logging.
- Related technologies (e.g., React vs. Angular) are explicitly flagged as `related_unverified` rather than exact matches.

## Limitations
- Trained on `snehaanbhawal/resume-dataset` (24 broad categories); niche or emerging job titles may receive low-confidence warnings (`confidence < 0.35`).
- Initial matching weights (40/25/15/10/10) are heuristic, not learned from hiring outcomes.
