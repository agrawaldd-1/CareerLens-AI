"""Magic-byte file validation and safe PDF/DOCX text + section extraction."""

import io
import re
from typing import Dict, Tuple
from fastapi import HTTPException, status
import pdfplumber
from docx import Document

PDF_MAGIC = b"%PDF-"
ZIP_MAGIC = b"PK\x03\x04"

SECTION_ALIASES = {
    "skills": ["skills", "technical skills", "core competencies", "technologies", "tech stack", "tools"],
    "experience": ["experience", "work experience", "professional experience", "employment history", "internships"],
    "projects": ["projects", "technical projects", "key projects", "academic projects", "personal projects"],
    "education": ["education", "academic background", "qualifications", "degrees"],
    "certifications": ["certifications", "certificates", "licenses", "courses"],
    "summary": ["summary", "professional summary", "objective", "profile", "about me"],
}


def validate_upload_signature(filename: str, content: bytes, max_bytes: int) -> str:
    """Verify file size, extension, and magic-byte signature."""
    if not content:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Uploaded file is empty.")
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum allowed size ({max_bytes // (1024 * 1024)} MB).",
        )

    lower = (filename or "").lower()
    if lower.endswith(".pdf"):
        if not content.startswith(PDF_MAGIC):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="File extension is .pdf but content does not match PDF signature.",
            )
        return "pdf"
    if lower.endswith(".docx"):
        if not content.startswith(ZIP_MAGIC):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="File extension is .docx but content does not match DOCX signature.",
            )
        return "docx"

    raise HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        detail="Unsupported file format. Only .pdf and .docx files are accepted.",
    )


def _clean_extracted_text(text: str) -> str:
    text = text.replace("\u2022", " ").replace("\u2013", "-").replace("\u2014", "-")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return "\n".join(line.strip() for line in text.splitlines()).strip()


def extract_text_from_bytes(content: bytes, file_type: str) -> str:
    """Extract clean text from validated PDF or DOCX bytes."""
    try:
        if file_type == "pdf":
            parts = []
            with pdfplumber.open(io.BytesIO(content)) as pdf:
                for page in pdf.pages[:25]:
                    txt = page.extract_text()
                    if txt:
                        parts.append(txt)
            full_text = _clean_extracted_text("\n".join(parts))
        elif file_type == "docx":
            doc = Document(io.BytesIO(content))
            parts = [p.text for p in doc.paragraphs if p.text and p.text.strip()]
            for table in doc.tables:
                for row in table.rows:
                    row_txt = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                    if row_txt:
                        parts.append(row_txt)
            full_text = _clean_extracted_text("\n".join(parts))
        else:
            raise ValueError("Unsupported file type.")
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Unable to parse {file_type.upper()} document: {exc}",
        )

    if len(full_text) < 30:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Document contains insufficient extractable text (may be scanned/image-only).",
        )
    return full_text


def detect_resume_sections(text: str) -> Dict[str, str]:
    """Segment extracted resume text into canonical sections using heading heuristics."""
    sections: Dict[str, list[str]] = {"general": []}
    current_section = "general"

    header_lookup = {}
    for canon, aliases in SECTION_ALIASES.items():
        for alias in aliases:
            header_lookup[alias] = canon

    for line in text.splitlines():
        stripped = line.strip()
        normalized = re.sub(r"[:\-|_]+$", "", stripped).strip().lower()
        if len(normalized) <= 40 and normalized in header_lookup:
            current_section = header_lookup[normalized]
            sections.setdefault(current_section, [])
            continue
        sections.setdefault(current_section, []).append(stripped)

    return {k: "\n".join(v).strip() for k, v in sections.items() if "\n".join(v).strip()}


def parse_resume_document(filename: str, content: bytes, max_bytes: int) -> Tuple[str, str, Dict[str, str]]:
    """Validate, extract text, and detect sections in one call."""
    file_type = validate_upload_signature(filename, content, max_bytes)
    text = extract_text_from_bytes(content, file_type)
    sections = detect_resume_sections(text)
    return file_type, text, sections
