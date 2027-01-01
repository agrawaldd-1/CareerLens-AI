"""O*NET-aligned skill taxonomy, alias normalization, and related-skill mapping."""

import re
from typing import Dict, List, Set, Tuple

# Canonical skill -> known aliases
SKILL_ALIASES: Dict[str, List[str]] = {
    "python": ["python3", "py"],
    "pytorch": ["torch"],
    "tensorflow": ["tf", "tf2"],
    "scikit-learn": ["sklearn", "scikit learn"],
    "javascript": ["js", "es6", "ecmascript"],
    "typescript": ["ts"],
    "react": ["react.js", "reactjs"],
    "angular": ["angularjs", "angular.js"],
    "vue": ["vue.js", "vuejs"],
    "node.js": ["nodejs", "node"],
    "fastapi": ["fast api"],
    "mongodb": ["mongo", "mongodb atlas"],
    "postgresql": ["postgres", "psql"],
    "kubernetes": ["k8s"],
    "docker": ["containerization"],
    "aws": ["amazon web services"],
    "gcp": ["google cloud", "google cloud platform"],
    "ci/cd": ["cicd", "github actions", "gitlab ci"],
    "nlp": ["natural language processing"],
    "transformers": ["hugging face", "huggingface"],
    "distilbert": ["distilbert-base-uncased"],
    "sentence-transformers": ["sbert", "sentence bert"],
    "tailwind css": ["tailwindcss", "tailwind"],
    "rest api": ["restful api", "rest apis", "restful"],
    "git": ["github", "gitlab"],
    "c++": ["cpp", "cplusplus"],
    "c#": ["csharp"],
    ".net": ["dotnet", "asp.net"],
    "sql": ["structured query language"],
    "jwt": ["json web token", "json web tokens"],
}

# Related technologies that must NOT be treated as interchangeable exact matches
RELATED_SKILL_GROUPS: List[Set[str]] = [
    {"react", "angular", "vue"},
    {"pytorch", "tensorflow", "keras"},
    {"mongodb", "postgresql", "mysql", "sqlite"},
    {"fastapi", "django", "flask", "express"},
    {"aws", "gcp", "azure"},
    {"javascript", "typescript"},
    {"python", "r"},
    {"docker", "podman"},
]

# Build reverse alias lookup
ALIAS_TO_CANONICAL: Dict[str, str] = {}
for canon, aliases in SKILL_ALIASES.items():
    ALIAS_TO_CANONICAL[canon] = canon
    for alias in aliases:
        ALIAS_TO_CANONICAL[alias.lower()] = canon


def normalize_skill(skill: str) -> str:
    s = skill.strip().lower().rstrip(".,;:")
    return ALIAS_TO_CANONICAL.get(s, s)


def get_related_skills(canonical_skill: str) -> Set[str]:
    related: Set[str] = set()
    for grp in RELATED_SKILL_GROUPS:
        if canonical_skill in grp:
            related.update(grp - {canonical_skill})
    return related


def extract_known_skills(text: str) -> List[str]:
    """Deterministic dictionary-based skill extraction with boundary checks."""
    t_lower = text.lower()
    found: Set[str] = set()
    for term, canon in ALIAS_TO_CANONICAL.items():
        pattern = r"(?<!\w)" + re.escape(term) + r"(?!\w)"
        if re.search(pattern, t_lower):
            found.add(canon)
    return sorted(found)


def extract_hybrid_entities(text: str) -> Dict[str, List[str]]:
    """Extract skills, degrees, certifications, and experience mentions deterministically."""
    skills = extract_known_skills(text)
    degrees = sorted(set(re.findall(
        r"\b(?:B\.S\.|B\.Tech|B\.E\.|M\.S\.|M\.Tech|M\.Sc\.|Ph\.D\.|Bachelor(?:'s)?|Master(?:'s)?|MBA)\b",
        text,
        flags=re.IGNORECASE,
    )))
    experience_mentions = sorted(set(re.findall(
        r"\b\d+\+?\s+(?:years?|yrs?)(?:\s+of\s+experience)?\b",
        text,
        flags=re.IGNORECASE,
    )))
    certifications = sorted(set(re.findall(
        r"\b(?:AWS\s+Certified[^\n,;]*|Google\s+Cloud\s+Certified[^\n,;]*|PMP|CKA|TensorFlow\s+Developer)\b",
        text,
        flags=re.IGNORECASE,
    )))
    return {
        "skills": skills,
        "degrees": degrees,
        "experience_mentions": experience_mentions,
        "certifications": certifications,
    }


def find_skill_evidence(text: str, canonical_skill: str) -> Tuple[bool, str | None, str | None]:
    """Check if canonical skill or any alias appears in text and return snippet."""
    candidates = [canonical_skill] + SKILL_ALIASES.get(canonical_skill, [])
    sentences = re.split(r"(?<=[.!?\n])\s+", text)
    for cand in candidates:
        pat = re.compile(r"(?<!\w)" + re.escape(cand) + r"(?!\w)", re.IGNORECASE)
        for sent in sentences:
            if pat.search(sent):
                return True, sent.strip()[:220], cand if cand != canonical_skill else None
    return False, None, None
