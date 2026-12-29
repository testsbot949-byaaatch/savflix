from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=True)  # null for Google later
    name = Column(String, nullable=True)
    google_id = Column(String, unique=True, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True)

    history = relationship("WatchHistory", back_populates="user")
    downloads = relationship("Download", back_populates="user")

class WatchHistory(Base):
    __tablename__ = "watch_history"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    tmdb_id = Column(Integer, index=True)
    media_type = Column(String)  # movie / tv
    title = Column(String)
    poster_path = Column(String, nullable=True)
    watched_at = Column(DateTime, default=datetime.utcnow)
    progress = Column(Integer, default=0)  # percent

    user = relationship("User", back_populates="history")

class Download(Base):
    __tablename__ = "downloads"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    tmdb_id = Column(Integer, index=True)
    media_type = Column(String)
    title = Column(String)
    magnet = Column(Text, nullable=True)
    quality = Column(String, nullable=True)
    size = Column(String, nullable=True)
    status = Column(String, default="pending")  # pending / started / completed
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="downloads")
