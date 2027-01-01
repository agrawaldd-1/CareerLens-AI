"""Optional Gemini integration (disabled by default, PII-redacted, prompt-injection guarded)."""

import logging
from typing import Optional
from app.config import get_settings
from app.utils.security import redact_pii_for_logs

logger = logging.getLogger(__name__)


def generate_optional_gemini_explanation(
    jd_title: str,
    matched_skills: list[str],
    missing_skills: list[str],
    compatibility_score: float,
) -> Optional[str]:
    """Generate natural-language improvement advice only if GEMINI_ENABLED=true and key is set."""
    settings = get_settings()
    if not settings.gemini_enabled or not settings.gemini_api_key:
        return None

    try:
        from google import genai
        client = genai.Client(api_key=settings.gemini_api_key)
        safe_title = redact_pii_for_logs(jd_title)[:150]
        prompt = (
            "You are a career coach assistant. Provide 3 concise, honest resume improvement tips "
            "based ONLY on the structured summary below. Never suggest fabricating skills or experience.\n\n"
            f"Target Role: {safe_title}\n"
            f"Document Compatibility Score: {compatibility_score}%\n"
            f"Matched Skills: {', '.join(matched_skills[:15])}\n"
            f"Missing Skills: {', '.join(missing_skills[:15])}\n"
        )
        resp = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
        )
        return resp.text.strip() if resp and resp.text else None
    except Exception as exc:
        logger.warning("Optional Gemini explanation failed gracefully: %s", exc)
        return None
