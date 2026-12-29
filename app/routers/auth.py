from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from passlib.context import CryptContext
from datetime import datetime, timedelta
from jose import jwt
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

@router.post("/history")
async def add_history(data: HistoryIn, db: AsyncSession = Depends(get_db)):
    # For now accept without strict auth; later require token
    # In production extract user from JWT
    history = WatchHistory(**data.dict(), user_id=1)  # placeholder; wire real user later
    db.add(history)
    await db.commit()
    return {"ok": True}

@router.get("/history")
async def get_history(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(WatchHistory).order_by(WatchHistory.watched_at.desc()).limit(50))
    items = result.scalars().all()
    return [{"tmdb_id": h.tmdb_id, "title": h.title, "media_type": h.media_type, "poster_path": h.poster_path, "watched_at": h.watched_at.isoformat()} for h in items]

@router.post("/downloads")
async def add_download(data: DownloadIn, db: AsyncSession = Depends(get_db)):
    dl = Download(**data.dict(), user_id=1)
    db.add(dl)
    await db.commit()
    return {"ok": True}

@router.get("/downloads")
async def get_downloads(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Download).order_by(Download.created_at.desc()).limit(50))
    items = result.scalars().all()
    return [{"tmdb_id": d.tmdb_id, "title": d.title, "quality": d.quality, "size": d.size, "status": d.status, "created_at": d.created_at.isoformat()} for d in items]
