from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from passlib.context import CryptContext
from datetime import datetime, timedelta
from jose import jwt, JWTError
from pydantic import BaseModel
from typing import Optional

from app.database import get_db
from app.models_db import User, WatchHistory, Download
from app.config import get_settings

router = APIRouter(prefix="/auth", tags=["Auth & User"])
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
settings = get_settings()
SECRET = "savflix-secret-change-me-in-prod"
ALGORITHM = "HS256"

class RegisterIn(BaseModel):
    email: str
    password: str
    name: Optional[str] = None

class LoginIn(BaseModel):
    email: str
    password: str

class HistoryIn(BaseModel):
    tmdb_id: int
    media_type: str
    title: str
    poster_path: Optional[str] = None
    progress: int = 0

class DownloadIn(BaseModel):
    tmdb_id: int
    media_type: str
    title: str
    magnet: Optional[str] = None
    quality: Optional[str] = None
    size: Optional[str] = None

def create_token(user_id: int) -> str:
    expire = datetime.utcnow() + timedelta(days=30)
    return jwt.encode({"sub": str(user_id), "exp": expire}, SECRET, algorithm=ALGORITHM)

async def get_current_user(
    authorization: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db),
) -> User:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated")
    token = authorization.split(" ", 1)[1]
    try:
        payload = jwt.decode(token, SECRET, algorithms=[ALGORITHM])
        user_id = int(payload.get("sub"))
    except (JWTError, ValueError, TypeError):
        raise HTTPException(status_code=401, detail="Invalid token")

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found")
    return user

@router.post("/register")
async def register(data: RegisterIn, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == data.email))
    if result.scalar_one_or_none():
        raise HTTPException(400, "Email already registered")
    user = User(
        email=data.email,
        hashed_password=pwd_context.hash(data.password),
        name=data.name or data.email.split("@")[0],
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return {"token": create_token(user.id), "user": {"id": user.id, "email": user.email, "name": user.name}}

@router.post("/login")
async def login(data: LoginIn, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == data.email))
    user = result.scalar_one_or_none()
    if not user or not user.hashed_password or not pwd_context.verify(data.password, user.hashed_password):
        raise HTTPException(401, "Invalid credentials")
    return {"token": create_token(user.id), "user": {"id": user.id, "email": user.email, "name": user.name}}

@router.get("/me")
async def me(current_user: User = Depends(get_current_user)):
    return {"id": current_user.id, "email": current_user.email, "name": current_user.name}

@router.post("/history")
async def add_history(
    data: HistoryIn,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    history = WatchHistory(
        user_id=current_user.id,
        tmdb_id=data.tmdb_id,
        media_type=data.media_type,
        title=data.title,
        poster_path=data.poster_path,
        progress=data.progress,
    )
    db.add(history)
    await db.commit()
    return {"ok": True}

@router.get("/history")
async def get_history(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(WatchHistory)
        .where(WatchHistory.user_id == current_user.id)
        .order_by(WatchHistory.watched_at.desc())
        .limit(50)
    )
    items = result.scalars().all()
    return [
        {
            "tmdb_id": h.tmdb_id,
            "title": h.title,
            "media_type": h.media_type,
            "poster_path": h.poster_path,
            "progress": h.progress,
            "watched_at": h.watched_at.isoformat() if h.watched_at else None,
        }
        for h in items
    ]

@router.post("/downloads")
async def add_download(
    data: DownloadIn,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    dl = Download(
        user_id=current_user.id,
        tmdb_id=data.tmdb_id,
        media_type=data.media_type,
        title=data.title,
        magnet=data.magnet,
        quality=data.quality,
        size=data.size,
    )
    db.add(dl)
    await db.commit()
    return {"ok": True}

@router.get("/downloads")
async def get_downloads(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Download)
        .where(Download.user_id == current_user.id)
        .order_by(Download.created_at.desc())
        .limit(50)
    )
    items = result.scalars().all()
    return [
        {
            "tmdb_id": d.tmdb_id,
            "title": d.title,
            "quality": d.quality,
            "size": d.size,
            "status": d.status,
            "created_at": d.created_at.isoformat() if d.created_at else None,
        }
        for d in items
    ]
