"""Resume-JD matching analysis, batch comparison, and history routes."""

from datetime import datetime, timezone
from typing import List, Optional
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.config import get_settings
from app.database import get_db
from app.ml.semantic_matcher import semantic_engine
from app.models import (
    ANALYSES_COLLECTION,
    JOBS_COLLECTION,
    RECOMMENDATIONS_COLLECTION,
    RESUMES_COLLECTION,
)
from app.schemas.analysis import (
    AnalysisListResponse,
    AnalysisResponse,
    AnalyzeRequest,
    BatchAnalyzeRequest,
)
from app.services.gemini_service import generate_optional_gemini_explanation
from app.utils.security import get_current_user_id

router = APIRouter(tags=["Analyses"])


def _to_oid(raw_id: str):
    try:
        return ObjectId(raw_id)
    except Exception:
        return raw_id


def _serialize_analysis(doc: dict) -> AnalysisResponse:
    return AnalysisResponse(
        id=str(doc["_id"]),
        owner_id=doc["owner_id"],
        resume_id=doc["resume_id"],
        resume_filename=doc.get("resume_filename", "resume"),
        jd_id=doc.get("jd_id"),
        jd_title=doc["jd_title"],
        overall_compatibility_score=doc["overall_compatibility_score"],
        section_scores=doc["section_scores"],
        skill_coverage_percent=doc["skill_coverage_percent"],
        matched_skills=doc.get("matched_skills", []),
        missing_skills=doc.get("missing_skills", []),
        related_skills=doc.get("related_skills", []),
        evidence_snippets=doc.get("evidence_snippets", []),
        recommendations=doc.get("recommendations", []),
        gemini_explanation=doc.get("gemini_explanation"),
        model_versions=doc.get("model_versions", {}),
        created_at=doc["created_at"],
    )


async def _resolve_jd_fields(payload, user_id: str, db):
    if payload.job_id:
        jd_doc = await db[JOBS_COLLECTION].find_one({"_id": _to_oid(payload.job_id), "owner_id": user_id})
        if not jd_doc:
            raise HTTPException(status_code=404, detail="Job description not found.")
        return (
            str(jd_doc["_id"]),
            jd_doc["title"],
            jd_doc["description"],
            jd_doc.get("required_skills", []),
            jd_doc.get("preferred_skills", []),
            jd_doc.get("responsibilities", ""),
            jd_doc.get("qualifications", ""),
        )
    if not payload.jd_description or len(payload.jd_description.strip()) < 20:
        raise HTTPException(
            status_code=422,
            detail="Provide either a valid job_id or jd_description (at least 20 characters).",
        )
    return (
        None,
        (payload.jd_title or "Target Role").strip(),
        payload.jd_description.strip(),
        payload.jd_required_skills,
        payload.jd_preferred_skills,
        payload.jd_responsibilities,
        payload.jd_qualifications,
    )


@router.post("/api/analyze", response_model=AnalysisResponse, status_code=status.HTTP_201_CREATED)
async def analyze_single(
    payload: AnalyzeRequest,
    user_id: str = Depends(get_current_user_id),
    db=Depends(get_db),
):
    if db is None:
        raise HTTPException(status_code=503, detail="Database unavailable.")

    resume_doc = await db[RESUMES_COLLECTION].find_one({"_id": _to_oid(payload.resume_id), "owner_id": user_id})
    if not resume_doc:
        raise HTTPException(status_code=404, detail="Resume not found.")

    jd_id, jd_title, jd_desc, req_sk, pref_sk, resp, qual = await _resolve_jd_fields(payload, user_id, db)

    result = semantic_engine.analyze_match(
        resume_text=resume_doc["extracted_text"],
        resume_sections=resume_doc.get("sections", {}),
        jd_title=jd_title,
        jd_description=jd_desc,
        jd_required_skills=req_sk,
        jd_preferred_skills=pref_sk,
        jd_responsibilities=resp,
        jd_qualifications=qual,
    )

    gemini_text = None
    if payload.use_gemini_insights:
        gemini_text = generate_optional_gemini_explanation(
            jd_title=jd_title,
            matched_skills=[m["skill"] for m in result["matched_skills"]],
            missing_skills=[m["skill"] for m in result["missing_skills"]],
            compatibility_score=result["overall_compatibility_score"],
        )

    now = datetime.now(timezone.utc)
    doc = {
        "owner_id": user_id,
        "resume_id": str(resume_doc["_id"]),
        "resume_filename": resume_doc.get("filename", "resume"),
        "jd_id": jd_id,
        "jd_title": jd_title,
        "gemini_explanation": gemini_text,
        "created_at": now,
        **result,
    }
    ins = await db[ANALYSES_COLLECTION].insert_one(doc)
    doc["_id"] = ins.inserted_id

    for rec in result["recommendations"]:
        await db[RECOMMENDATIONS_COLLECTION].insert_one({
            "owner_id": user_id,
            "analysis_id": str(ins.inserted_id),
            "type": rec["type"],
            "text": rec["text"],
            "supporting_evidence": rec["supporting_evidence"],
            "created_at": now,
        })

    return _serialize_analysis(doc)


@router.post("/api/analyze/batch", response_model=List[AnalysisResponse], status_code=status.HTTP_201_CREATED)
async def analyze_batch(
    payload: BatchAnalyzeRequest,
    user_id: str = Depends(get_current_user_id),
    db=Depends(get_db),
):
    if db is None:
        raise HTTPException(status_code=503, detail="Database unavailable.")

    settings = get_settings()
    if len(payload.resume_ids) > settings.max_batch_size:
        raise HTTPException(
            status_code=422,
            detail=f"Batch size exceeds maximum limit of {settings.max_batch_size} resumes.",
        )

    jd_id, jd_title, jd_desc, req_sk, pref_sk, resp, qual = await _resolve_jd_fields(payload, user_id, db)

    results: List[AnalysisResponse] = []
    now = datetime.now(timezone.utc)

    for rid in payload.resume_ids:
        resume_doc = await db[RESUMES_COLLECTION].find_one({"_id": _to_oid(rid), "owner_id": user_id})
        if not resume_doc:
            raise HTTPException(status_code=404, detail=f"Resume {rid} not found.")
        match = semantic_engine.analyze_match(
            resume_text=resume_doc["extracted_text"],
            resume_sections=resume_doc.get("sections", {}),
            jd_title=jd_title,
            jd_description=jd_desc,
            jd_required_skills=req_sk,
            jd_preferred_skills=pref_sk,
            jd_responsibilities=resp,
            jd_qualifications=qual,
        )
        doc = {
            "owner_id": user_id,
            "resume_id": str(resume_doc["_id"]),
            "resume_filename": resume_doc.get("filename", "resume"),
            "jd_id": jd_id,
            "jd_title": jd_title,
            "gemini_explanation": None,
            "created_at": now,
            **match,
        }
        ins = await db[ANALYSES_COLLECTION].insert_one(doc)
        doc["_id"] = ins.inserted_id
        results.append(_serialize_analysis(doc))

    results.sort(key=lambda r: r.overall_compatibility_score, reverse=True)
    return results


@router.get("/api/analyses", response_model=AnalysisListResponse)
async def list_analyses(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    search: Optional[str] = Query(None, max_length=100),
    user_id: str = Depends(get_current_user_id),
    db=Depends(get_db),
):
    if db is None:
        raise HTTPException(status_code=503, detail="Database unavailable.")
    query: dict = {"owner_id": user_id}
    if search and search.strip():
        query["jd_title"] = {"$regex": search.strip(), "$options": "i"}
    total = await db[ANALYSES_COLLECTION].count_documents(query)
    skip = (page - 1) * page_size
    cursor = db[ANALYSES_COLLECTION].find(query).sort("created_at", -1).skip(skip).limit(page_size)
    docs = await cursor.to_list(length=page_size)
    return AnalysisListResponse(
        items=[_serialize_analysis(d) for d in docs],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/api/analyses/{analysis_id}", response_model=AnalysisResponse)
async def get_analysis(analysis_id: str, user_id: str = Depends(get_current_user_id), db=Depends(get_db)):
    if db is None:
        raise HTTPException(status_code=503, detail="Database unavailable.")
    doc = await db[ANALYSES_COLLECTION].find_one({"_id": _to_oid(analysis_id), "owner_id": user_id})
    if not doc:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    return _serialize_analysis(doc)


@router.delete("/api/analyses/{analysis_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_analysis(analysis_id: str, user_id: str = Depends(get_current_user_id), db=Depends(get_db)):
    if db is None:
        raise HTTPException(status_code=503, detail="Database unavailable.")
    res = await db[ANALYSES_COLLECTION].delete_one({"_id": _to_oid(analysis_id), "owner_id": user_id})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    await db[RECOMMENDATIONS_COLLECTION].delete_many({"analysis_id": analysis_id, "owner_id": user_id})
