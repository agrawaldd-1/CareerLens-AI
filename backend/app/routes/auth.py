"""Authentication routes: register, login, and current user."""

from datetime import datetime, timezone
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status

from app.config import get_settings
from app.database import get_db
from app.models import USERS_COLLECTION
from app.schemas.auth import TokenResponse, UserLoginRequest, UserRegisterRequest, UserResponse
from app.utils.security import create_access_token, get_current_user_id, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _require_db(db):
    if db is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection is unavailable.",
        )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: UserRegisterRequest, db=Depends(get_db)):
    _require_db(db)
    email = payload.email.lower().strip()
    existing = await db[USERS_COLLECTION].find_one({"email": email})
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    now = datetime.now(timezone.utc)
    doc = {
        "name": payload.name.strip(),
        "email": email,
        "password_hash": hash_password(payload.password),
        "created_at": now,
    }
    res = await db[USERS_COLLECTION].insert_one(doc)
    user_id = str(res.inserted_id)

    settings = get_settings()
    token = create_access_token(user_id, {"email": email})
    return TokenResponse(
        access_token=token,
        expires_in_minutes=settings.jwt_expire_minutes,
        user=UserResponse(id=user_id, name=doc["name"], email=email, created_at=now),
    )


@router.post("/login", response_model=TokenResponse)
async def login(payload: UserLoginRequest, db=Depends(get_db)):
    _require_db(db)
    email = payload.email.lower().strip()
    user = await db[USERS_COLLECTION].find_one({"email": email})
    if not user or not verify_password(payload.password, user.get("password_hash", "")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    user_id = str(user["_id"])
    settings = get_settings()
    token = create_access_token(user_id, {"email": email})
    return TokenResponse(
        access_token=token,
        expires_in_minutes=settings.jwt_expire_minutes,
        user=UserResponse(
            id=user_id,
            name=user["name"],
            email=user["email"],
            created_at=user["created_at"],
        ),
    )


@router.get("/me", response_model=UserResponse)
async def get_me(user_id: str = Depends(get_current_user_id), db=Depends(get_db)):
    _require_db(db)
    try:
        oid = ObjectId(user_id)
    except Exception:
        oid = user_id

    user = await db[USERS_COLLECTION].find_one({"_id": oid})
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    return UserResponse(
        id=str(user["_id"]),
        name=user["name"],
        email=user["email"],
        created_at=user["created_at"],
    )
