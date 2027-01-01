"""Job description CRUD routes."""

from datetime import datetime, timezone
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.database import get_db
from app.models import JOBS_COLLECTION
from app.schemas.job import JobCreateRequest, JobListResponse, JobResponse
from app.utils.security import get_current_user_id

router = APIRouter(prefix="/api/jobs", tags=["Job Descriptions"])


def _to_oid(raw_id: str):
    try:
        return ObjectId(raw_id)
    except Exception:
        return raw_id


def _serialize_job(doc: dict) -> JobResponse:
    return JobResponse(
        id=str(doc["_id"]),
        owner_id=doc["owner_id"],
        title=doc["title"],
        description=doc["description"],
        required_skills=doc.get("required_skills", []),
        preferred_skills=doc.get("preferred_skills", []),
        responsibilities=doc.get("responsibilities", ""),
        qualifications=doc.get("qualifications", ""),
        created_at=doc["created_at"],
    )


@router.post("", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
async def create_job(payload: JobCreateRequest, user_id: str = Depends(get_current_user_id), db=Depends(get_db)):
    if db is None:
        raise HTTPException(status_code=503, detail="Database unavailable.")
    now = datetime.now(timezone.utc)
    doc = {
        "owner_id": user_id,
        "title": payload.title.strip(),
        "description": payload.description.strip(),
        "required_skills": [s.strip() for s in payload.required_skills if s.strip()],
        "preferred_skills": [s.strip() for s in payload.preferred_skills if s.strip()],
        "responsibilities": payload.responsibilities.strip(),
        "qualifications": payload.qualifications.strip(),
        "created_at": now,
    }
    res = await db[JOBS_COLLECTION].insert_one(doc)
    doc["_id"] = res.inserted_id
    return _serialize_job(doc)


@router.get("", response_model=JobListResponse)
async def list_jobs(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    user_id: str = Depends(get_current_user_id),
    db=Depends(get_db),
):
    if db is None:
        raise HTTPException(status_code=503, detail="Database unavailable.")
    query = {"owner_id": user_id}
    total = await db[JOBS_COLLECTION].count_documents(query)
    skip = (page - 1) * page_size
    cursor = db[JOBS_COLLECTION].find(query).sort("created_at", -1).skip(skip).limit(page_size)
    docs = await cursor.to_list(length=page_size)
    return JobListResponse(items=[_serialize_job(d) for d in docs], total=total, page=page, page_size=page_size)


@router.get("/{job_id}", response_model=JobResponse)
async def get_job(job_id: str, user_id: str = Depends(get_current_user_id), db=Depends(get_db)):
    if db is None:
        raise HTTPException(status_code=503, detail="Database unavailable.")
    doc = await db[JOBS_COLLECTION].find_one({"_id": _to_oid(job_id), "owner_id": user_id})
    if not doc:
        raise HTTPException(status_code=404, detail="Job description not found.")
    return _serialize_job(doc)


@router.delete("/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_job(job_id: str, user_id: str = Depends(get_current_user_id), db=Depends(get_db)):
    if db is None:
        raise HTTPException(status_code=503, detail="Database unavailable.")
    res = await db[JOBS_COLLECTION].delete_one({"_id": _to_oid(job_id), "owner_id": user_id})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Job description not found.")
