"""Model readiness, metrics, and classification schemas."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ClassifyTextRequest(BaseModel):
    text: str = Field(..., min_length=30, max_length=50000)
    model_name: str = Field(default="champion")


class ClassifyTextResponse(BaseModel):
    predicted_category: str
    confidence: float
    low_confidence_warning: bool
    top_predictions: List[Dict[str, Any]]
    model_used: str
    model_version: str


class ModelsStatusResponse(BaseModel):
    artifacts_loaded: bool
    manifest_verified: bool
    is_smoke_artifact: bool = False
    schema_version: Optional[int] = None
    training_status: str
    model_version: Optional[str] = None
    serving_profile: str = "full"
    runtime_engine: str = "none"
    quantization_precision: str = "none"
    model_variant: str = "untrained"
    champion_models: Dict[str, str] = Field(default_factory=dict)
    available_classifiers: List[str] = Field(default_factory=list)
    evaluated_models: List[str] = Field(default_factory=list)
    semantic_model: str
    unavailable_reason: Optional[str] = None
