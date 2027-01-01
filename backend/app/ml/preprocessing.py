"""Reusable NLP preprocessing matching the Colab training pipeline."""

import re
import unicodedata

TECH_PRESERVE = {
    "c++": "cplusplus",
    "c#": "csharp",
    ".net": "dotnet",
    "node.js": "nodejs",
    "react.js": "reactjs",
    "ci/cd": "cicd",
}

_RE_HTML = re.compile(r"<[^>]+>")
_RE_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_RE_PHONE = re.compile(r"(?:\+?\d{1,3}[\s.-]?)?(?:\(\d{3}\)|\d{3})[\s.-]?\d{3}[\s.-]?\d{4}")
_RE_URL = re.compile(r"https?://\S+|www\.\S+")


def clean_base_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", str(text))
    text = _RE_HTML.sub(" ", text)
    text = _RE_EMAIL.sub(" [EMAIL] ", text)
    text = _RE_PHONE.sub(" [PHONE] ", text)
    text = _RE_URL.sub(" [URL] ", text)
    return re.sub(r"\s+", " ", text).strip()


def preprocess_for_tfidf(text: str) -> str:
    t = clean_base_text(text).lower()
    for k, v in TECH_PRESERVE.items():
        t = t.replace(k, f" {v} ")
    t = re.sub(r"[^a-z0-9\s]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def preprocess_for_sequence(text: str) -> list[str]:
    return preprocess_for_tfidf(text).split()


def preprocess_for_transformer(text: str) -> str:
    return clean_base_text(text)
