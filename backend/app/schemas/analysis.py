"""Resume-JD matching and skill gap analysis schemas."""

from datetime import datetime
from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class AnalyzeRequest(BaseModel):
    resume_id: str
    job_id: Optional[str] = None
    jd_title: Optional[str] = None
    jd_description: Optional[str] = None
    jd_required_skills: List[str] = Field(default_factory=list)
    jd_preferred_skills: List[str] = Field(default_factory=list)
    jd_responsibilities: str = ""
    jd_qualifications: str = ""
    use_gemini_insights: bool = False


class BatchAnalyzeRequest(BaseModel):
    resume_ids: List[str] = Field(..., min_length=1, max_length=5)
    job_id: Optional[str] = None
    jd_title: Optional[str] = None
    jd_description: Optional[str] = None
    jd_required_skills: List[str] = Field(default_factory=list)
    jd_preferred_skills: List[str] = Field(default_factory=list)
    jd_responsibilities: str = ""
    jd_qualifications: str = ""


class SkillMatchItem(BaseModel):
    skill: str
    status: str  # exact_match | semantic_match | related_unverified | missing
    similarity: float
    evidence_snippet: Optional[str] = None
    matched_alias: Optional[str] = None


class RecommendationItem(BaseModel):
    type: str
    text: str
    supporting_evidence: str


class AnalysisResponse(BaseModel):
    id: str
    owner_id: str
    resume_id: str
    resume_filename: str
    jd_id: Optional[str] = None
    jd_title: str
    overall_compatibility_score: float
    section_scores: Dict[str, float]
    skill_coverage_percent: float
    matched_skills: List[SkillMatchItem]
    missing_skills: List[SkillMatchItem]
    related_skills: List[SkillMatchItem]
    evidence_snippets: List[str]
    recommendations: List[RecommendationItem]
    gemini_explanation: Optional[str] = None
    model_versions: Dict[str, str]
    disclaimer: str = (
        "CareerLens AI is a resume improvement and document relevance assistant, "
        "not an automated hiring decision or probability predictor."
    )
    created_at: datetime


class AnalysisListResponse(BaseModel):
    items: List[AnalysisResponse]
    total: int
    page: int
    page_size: int
