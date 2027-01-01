"""Model status, verified metrics, and classification endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.ml.artifact_manager import artifact_manager
from app.schemas.model_info import ClassifyTextRequest, ClassifyTextResponse, ModelsStatusResponse
from app.utils.security import get_current_user_id

router = APIRouter(prefix="/api/models", tags=["Models"])


@router.get("", response_model=ModelsStatusResponse)
async def get_models_status():
    return ModelsStatusResponse(
        artifacts_loaded=artifact_manager.artifacts_loaded,
        manifest_verified=artifact_manager.manifest_verified,
        training_status=artifact_manager.manifest.get("training_status", "NOT_EXECUTED"),
        model_version=artifact_manager.model_version if artifact_manager.artifacts_loaded else None,
        champion_models=artifact_manager.manifest.get("champion_models", {}),
        available_classifiers=artifact_manager.available_classifiers(),
        unavailable_reason=artifact_manager.unavailable_reason,
    )


@router.get("/metrics")
async def get_models_metrics():
    if not artifact_manager.artifacts_loaded:
        return {
            "artifacts_loaded": False,
            "training_status": "NOT_EXECUTED",
            "message": artifact_manager.unavailable_reason,
            "classification": [],
            "semantic_matching": [],
        }
    return {
        "artifacts_loaded": True,
        "training_status": artifact_manager.manifest.get("training_status", "COMPLETED"),
        "model_version": artifact_manager.model_version,
        **artifact_manager.metrics_summary,
    }


@router.post("/classify", response_model=ClassifyTextResponse)
async def classify_text(
    payload: ClassifyTextRequest,
    _user_id: str = Depends(get_current_user_id),
):
    if not artifact_manager.artifacts_loaded:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=artifact_manager.unavailable_reason or "Trained classification artifacts are not loaded.",
        )
    try:
        res = artifact_manager.classify_resume(payload.text, model_name=payload.model_name)
        return ClassifyTextResponse(**res)
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))
