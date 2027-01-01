# CareerLens AI — Privacy Policy & Data Handling

- **No Original Binary Storage:** Uploaded PDF/DOCX files are parsed in memory; only extracted text and structured metadata are stored in MongoDB Atlas.
- **PII Redaction:** Emails, phone numbers, and URLs are masked (`[EMAIL]`, `[PHONE]`, `[URL]`) before ML preprocessing, logging, and optional Gemini calls.
- **Optional External LLM:** Gemini integration is **disabled by default** (`GEMINI_ENABLED=false`) and requires explicit user opt-in per request (`use_gemini_insights=true`).
- **User Deletion Rights:** Users can delete individual resumes, job descriptions, and analyses (including cascading recommendation deletions) at any time.
