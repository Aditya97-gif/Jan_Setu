"""
Jan Setu · Auth Router
─────────────────────
JWT-based auth endpoints: login, refresh, logout, me.
Supports both password login and anonymous device tokens.
"""
from typing import Optional
import uuid
import hashlib

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel

from apps.api.core.auth import (
    create_access_token,
    create_refresh_token,
    verify_token,
    get_current_user,
    get_password_hash,
    verify_password,
)
from apps.api.core.db import get_db
from apps.api.core.config import settings

router = APIRouter(prefix="/api/auth", tags=["Auth"])


# ── Schemas ──────────────────────────────────────────────────────────

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds


class RefreshRequest(BaseModel):
    refresh_token: str


class RegisterRequest(BaseModel):
    email: Optional[str] = None
    phone: Optional[str] = None
    password: str
    display_name: Optional[str] = None
    language: str = "en"


class UserOut(BaseModel):
    id: str
    email: Optional[str]
    phone: Optional[str]
    role: str
    display_name: Optional[str]
    language: str

    model_config = {"from_attributes": True}


class DeviceTokenResponse(BaseModel):
    device_token: str
    message: str = "Anonymous session token issued"


# ── Helpers ───────────────────────────────────────────────────────────

def _user_to_out(user) -> UserOut:
    return UserOut(
        id=str(user.id),
        email=user.email,
        phone=user.phone,
        role=user.role,
        display_name=user.display_name,
        language=user.language,
    )


async def _get_user_by_email_or_phone(db: AsyncSession, identifier: str):
    """Look up user by email or phone."""
    from apps.api.models import User
    # Try email first
    result = await db.execute(select(User).where(User.email == identifier))
    user = result.scalar_one_or_none()
    if user:
        return user
    # Try phone
    result = await db.execute(select(User).where(User.phone == identifier))
    return result.scalar_one_or_none()


# ── Endpoints ─────────────────────────────────────────────────────────

@router.post("/token", response_model=TokenResponse)
async def login(
    form: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
):
    """Login with email/phone + password → JWT pair."""
    user = await _get_user_by_email_or_phone(db, form.username)
    if not user or not user.hashed_pw:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not verify_password(form.password, user.hashed_pw):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(status_code=400, detail="Account disabled")

    subject = str(user.id)
    access = create_access_token(subject, {"role": user.role})
    refresh = create_refresh_token(subject)
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post("/register", response_model=TokenResponse, status_code=201)
async def register(
    body: RegisterRequest,
    db: AsyncSession = Depends(get_db),
):
    """Register a new citizen account."""
    from apps.api.models import User

    if not body.email and not body.phone:
        raise HTTPException(400, "email or phone required")

    # Duplicate check
    if body.email:
        existing = await db.execute(select(User).where(User.email == body.email))
        if existing.scalar_one_or_none():
            raise HTTPException(409, "Email already registered")
    if body.phone:
        existing = await db.execute(select(User).where(User.phone == body.phone))
        if existing.scalar_one_or_none():
            raise HTTPException(409, "Phone already registered")

    user = User(
        email=body.email,
        phone=body.phone,
        display_name=body.display_name,
        language=body.language,
        hashed_pw=get_password_hash(body.password),
        role="citizen",
        is_active=True,
    )
    db.add(user)
    await db.flush()

    subject = str(user.id)
    access = create_access_token(subject, {"role": user.role})
    refresh = create_refresh_token(subject)
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_tokens(body: RefreshRequest, db: AsyncSession = Depends(get_db)):
    """Exchange a refresh token for a new JWT pair."""
    from apps.api.models import User

    payload = verify_token(body.refresh_token)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    user_id = payload.get("sub")
    result = await db.execute(select(User).where(User.id == uuid.UUID(user_id)))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(401, "User not found or inactive")

    access = create_access_token(str(user.id), {"role": user.role})
    refresh = create_refresh_token(str(user.id))
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post("/logout")
async def logout():
    """Logout — client should discard tokens."""
    # Stateless JWT: nothing to invalidate server-side (use refresh token rotation in prod)
    return {"message": "Logged out successfully"}


@router.get("/me", response_model=UserOut)
async def get_me(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Return the current authenticated user's profile."""
    from apps.api.models import User

    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    raw_id = current_user.get("sub") or current_user.get("id")
    if not raw_id:
        raise HTTPException(status_code=401, detail="Invalid token payload")

    try:
        user_uuid = uuid.UUID(str(raw_id))
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid user id in token")

    result = await db.execute(select(User).where(User.id == user_uuid))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(404, "User not found")
    return _user_to_out(user)


@router.post("/device-token", response_model=DeviceTokenResponse)
async def issue_device_token(db: AsyncSession = Depends(get_db)):
    """
    Issue an anonymous device token for citizens who don't have an account.
    Returns a token hash stored in the DB.
    """
    from apps.api.models import DeviceToken

    raw = str(uuid.uuid4())
    token_hash = hashlib.sha256(raw.encode()).hexdigest()
    dt = DeviceToken(token_hash=token_hash)
    db.add(dt)
    await db.flush()
    return DeviceTokenResponse(device_token=raw)

