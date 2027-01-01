"""Job description schemas."""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class JobCreateRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=150)
    description: str = Field(..., min_length=20, max_length=20000)
    required_skills: List[str] = Field(default_factory=list)
    preferred_skills: List[str] = Field(default_factory=list)
    responsibilities: str = Field(default="", max_length=10000)
    qualifications: str = Field(default="", max_length=10000)


class JobResponse(BaseModel):
    id: str
    owner_id: str
    title: str
    description: str
    required_skills: List[str]
    preferred_skills: List[str]
    responsibilities: str
    qualifications: str
    created_at: datetime


class JobListResponse(BaseModel):
    items: List[JobResponse]
    total: int
    page: int
    page_size: int
