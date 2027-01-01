# CareerLens AI — Known Limitations

1. **Colab Execution Required for Trained Weights:** Training-dependent classification (`POST /api/models/classify`) returns `503 Service Unavailable` until `notebooks/CareerLens_AI.ipynb` is executed in Google Colab and `careerlens_artifacts.zip` is extracted into `backend/artifacts/`.
2. **NER Licensing Constraint:** Because `DataTurks-Engg/Entity-Recognition-In-Resumes-SpaCy` lacks an explicit open-source license, CareerLens AI uses a hybrid pretrained + O*NET-aligned dictionary + regex pipeline rather than redistributing unlicensed annotations.
3. **Heuristic Matching Weights:** The 40/25/15/10/10 section weights are initial heuristics, not learned from hiring outcomes.
4. **Scanned PDFs:** Image-only PDFs without embedded text cannot be parsed without OCR and are rejected with a clear `422` message.
5. **Free-Tier RAM:** Full Transformer/MPNet inference requires ≥ 2 GB RAM; 512 MB free tiers should use `LOAD_PRETRAINED_SBERT=false` or lightweight models.
