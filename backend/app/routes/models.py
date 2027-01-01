"""Model status, verified metrics, and classification endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.ml.artifact_manager import (
    SUPPORTED_SELECTORS,
    UnsupportedModelSelectorError,
    artifact_manager,
)
from app.ml.semantic_matcher import semantic_engine
from app.schemas.model_info import ClassifyTextRequest, ClassifyTextResponse, ModelsStatusResponse
from app.utils.security import get_current_user_id

router = APIRouter(prefix="/api/models", tags=["Models"])


@router.get("", response_model=ModelsStatusResponse)
async def get_models_status():
    evaluated = [
        m.get("classifier_id") or m.get("model")
        for m in artifact_manager.metrics_summary.get("classification", [])
        if isinstance(m, dict)
    ]
    return ModelsStatusResponse(
        artifacts_loaded=artifact_manager.artifacts_loaded,
        manifest_verified=artifact_manager.manifest_verified,
        is_smoke_artifact=artifact_manager.is_smoke_artifact,
        schema_version=artifact_manager.manifest.get("schema_version") if artifact_manager.artifacts_loaded else None,
        training_status=artifact_manager.training_status,
        model_version=artifact_manager.model_version if artifact_manager.artifacts_loaded else None,
        serving_profile=artifact_manager.serving_profile,
        runtime_engine=artifact_manager.runtime_engine,
        quantization_precision=artifact_manager.quantization_precision,
        model_variant=artifact_manager.model_variant,
        champion_models=artifact_manager.manifest.get("champion_models", {}) if artifact_manager.artifacts_loaded else {},
        available_classifiers=artifact_manager.available_classifiers(),
        evaluated_models=evaluated,
        semantic_model=semantic_engine.active_semantic_model_name,
        unavailable_reason=artifact_manager.unavailable_reason,
    )


@router.get("/metrics")
async def get_models_metrics():
    if not artifact_manager.artifacts_loaded:
        return {
            "artifacts_loaded": False,
            "is_smoke_artifact": False,
            "training_status": "NOT_TRAINED",
            "serving_profile": artifact_manager.serving_profile,
            "message": artifact_manager.unavailable_reason,
            "champion_models": {},
            "classification": [],
            "champion_test_metrics": None,
            "semantic_matching": [],
            "stsb_test_metrics": None,
        }
    return {
        "artifacts_loaded": True,
        "is_smoke_artifact": artifact_manager.is_smoke_artifact,
        "training_status": artifact_manager.training_status,
        "model_version": artifact_manager.model_version,
        "serving_profile": artifact_manager.serving_profile,
        "runtime_engine": artifact_manager.runtime_engine,
        "quantization_precision": artifact_manager.quantization_precision,
        "model_variant": artifact_manager.model_variant,
        "champion_models": artifact_manager.manifest.get("champion_models", {}),
        "quantization": artifact_manager.manifest.get("quantization"),
        **artifact_manager.metrics_summary,
    }


@router.post("/classify", response_model=ClassifyTextResponse)
async def classify_text(
    payload: ClassifyTextRequest,
    _user_id: str = Depends(get_current_user_id),
):
    selector = (payload.model_name or "champion").strip().lower()
    if selector not in SUPPORTED_SELECTORS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Unsupported model selector '{payload.model_name}'. Allowed: {', '.join(SUPPORTED_SELECTORS)}.",
        )
    if not artifact_manager.artifacts_loaded:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=artifact_manager.unavailable_reason or "Trained classification artifacts are not loaded.",
        )
    try:
        res = artifact_manager.classify_resume(payload.text, model_name=selector)
        return ClassifyTextResponse(**res)
    except UnsupportedModelSelectorError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc))
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))
