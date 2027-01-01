"""System health and readiness endpoints."""

from fastapi import APIRouter, status
from fastapi.responses import JSONResponse
from app.database import db_manager
from app.ml.artifact_manager import artifact_manager
from app.ml.semantic_matcher import semantic_engine

router = APIRouter(tags=["System"])


@router.get("/health")
async def health_check():
    return {
        "status": "ok",
        "service": "CareerLens AI API",
        "serving_profile": artifact_manager.serving_profile,
        "semantic_model": semantic_engine.active_semantic_model_name,
    }


@router.get("/ready")
async def readiness_check():
    database_ready = db_manager.connected
    model_ready = artifact_manager.artifacts_loaded and artifact_manager.manifest_verified
    application_ready = database_ready and model_ready
    payload = {
        "status": "ready" if application_ready else "degraded",
        "database_ready": database_ready,
        "database_connected": database_ready,
        "application_ready": application_ready,
        "model_ready": model_ready,
        "artifacts_loaded": artifact_manager.artifacts_loaded,
        "manifest_verified": artifact_manager.manifest_verified,
        "is_smoke_artifact": artifact_manager.is_smoke_artifact,
        "serving_profile": artifact_manager.serving_profile,
        "runtime_engine": artifact_manager.runtime_engine,
        "quantization_precision": artifact_manager.quantization_precision,
        "model_variant": artifact_manager.model_variant,
        "schema_version": artifact_manager.manifest.get("schema_version") if artifact_manager.artifacts_loaded else None,
        "training_status": artifact_manager.training_status,
        "model_version": artifact_manager.model_version,
        "semantic_model": semantic_engine.active_semantic_model_name,
        "unavailable_reason": artifact_manager.unavailable_reason,
    }
    if not application_ready:
        return JSONResponse(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, content=payload)
    return payload
