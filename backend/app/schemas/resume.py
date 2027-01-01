"""Resume upload and response schemas."""

from datetime import datetime
from typing import Dict, List, Optional
from pydantic import BaseModel


class ResumeResponse(BaseModel):
    id: str
    owner_id: str
    filename: str
    file_type: str
    extracted_text: str
    sections: Dict[str, str]
    extracted_skills: List[str]
    entities: Dict[str, List[str]]
    predicted_category: Optional[str] = None
    classification_confidence: Optional[float] = None
    low_confidence_warning: bool = False
    model_version: str
    created_at: datetime


class ResumeListResponse(BaseModel):
    items: List[ResumeResponse]
    total: int
    page: int
    page_size: int
