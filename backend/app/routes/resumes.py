"""Resume upload, listing, inspection, and deletion routes."""

from datetime import datetime, timezone
from bson import ObjectId
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status

from app.config import get_settings
from app.database import get_db
from app.ml.artifact_manager import artifact_manager
from app.ml.skill_taxonomy import extract_hybrid_entities
from app.models import RESUMES_COLLECTION
from app.schemas.resume import ResumeListResponse, ResumeResponse
from app.utils.file_parser import parse_resume_document
from app.utils.security import get_current_user_id

router = APIRouter(prefix="/api/resumes", tags=["Resumes"])


def _to_oid(raw_id: str):
    try:
        return ObjectId(raw_id)
    except Exception:
        return raw_id


def _serialize_resume(doc: dict) -> ResumeResponse:
    return ResumeResponse(
        id=str(doc["_id"]),
        owner_id=doc["owner_id"],
        filename=doc["filename"],
        file_type=doc["file_type"],
        extracted_text=doc["extracted_text"],
        sections=doc.get("sections", {}),
        extracted_skills=doc.get("extracted_skills", []),
        entities=doc.get("entities", {}),
        predicted_category=doc.get("predicted_category"),
        classification_confidence=doc.get("classification_confidence"),
        top_predictions=doc.get("top_predictions", []),
        low_confidence_warning=doc.get("low_confidence_warning", False),
        model_version=doc.get("model_version", "untrained"),
        created_at=doc["created_at"],
    )


@router.post("/upload", response_model=ResumeResponse, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: UploadFile = File(...),
    user_id: str = Depends(get_current_user_id),
    db=Depends(get_db),
):
    if db is None:
        raise HTTPException(status_code=503, detail="Database unavailable.")

    settings = get_settings()
    content = await file.read()
    file_type, text, sections = parse_resume_document(file.filename or "", content, settings.max_upload_bytes)
    entities = extract_hybrid_entities(text)

    predicted_category = None
    confidence = None
    top_predictions = []
    low_conf = False
    model_version = artifact_manager.model_version

    if artifact_manager.artifacts_loaded:
        try:
            cls_res = artifact_manager.classify_resume(text)
            predicted_category = cls_res["predicted_category"]
            confidence = cls_res["confidence"]
            top_predictions = cls_res.get("top_predictions", [])
            low_conf = cls_res["low_confidence_warning"]
        except RuntimeError:
            pass

    now = datetime.now(timezone.utc)
    doc = {
        "owner_id": user_id,
        "filename": file.filename or "resume",
        "file_type": file_type,
        "extracted_text": text,
        "sections": sections,
        "extracted_skills": entities["skills"],
        "entities": entities,
        "predicted_category": predicted_category,
        "classification_confidence": confidence,
        "top_predictions": top_predictions,
        "low_confidence_warning": low_conf,
        "model_version": model_version,
        "created_at": now,
    }
    res = await db[RESUMES_COLLECTION].insert_one(doc)
    doc["_id"] = res.inserted_id
    return _serialize_resume(doc)


@router.get("", response_model=ResumeListResponse)
async def list_resumes(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    user_id: str = Depends(get_current_user_id),
    db=Depends(get_db),
):
    if db is None:
        raise HTTPException(status_code=503, detail="Database unavailable.")
    query = {"owner_id": user_id}
    total = await db[RESUMES_COLLECTION].count_documents(query)
    skip = (page - 1) * page_size
    cursor = db[RESUMES_COLLECTION].find(query).sort("created_at", -1).skip(skip).limit(page_size)
    docs = await cursor.to_list(length=page_size)
    return ResumeListResponse(
        items=[_serialize_resume(d) for d in docs],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{resume_id}", response_model=ResumeResponse)
async def get_resume(resume_id: str, user_id: str = Depends(get_current_user_id), db=Depends(get_db)):
    if db is None:
        raise HTTPException(status_code=503, detail="Database unavailable.")
    doc = await db[RESUMES_COLLECTION].find_one({"_id": _to_oid(resume_id), "owner_id": user_id})
    if not doc:
        raise HTTPException(status_code=404, detail="Resume not found.")
    return _serialize_resume(doc)


@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_resume(resume_id: str, user_id: str = Depends(get_current_user_id), db=Depends(get_db)):
    if db is None:
        raise HTTPException(status_code=503, detail="Database unavailable.")
    res = await db[RESUMES_COLLECTION].delete_one({"_id": _to_oid(resume_id), "owner_id": user_id})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Resume not found.")
