from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.db.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class SessionRecord(Base):
    __tablename__ = "app_sessions"

    id = Column(String(64), primary_key=True)
    csrf_token = Column(String(64), nullable=False)
    image_secret = Column(String(128), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    last_seen_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class GoogleToken(Base):
    __tablename__ = "google_tokens"

    session_id = Column(String(64), ForeignKey("app_sessions.id", ondelete="CASCADE"), primary_key=True)
    email = Column(String(320), nullable=True)
    scopes = Column(Text, nullable=False)
    access_token_enc = Column(Text, nullable=False)
    refresh_token_enc = Column(Text, nullable=True)
    token_type = Column(String(32), default="Bearer")
    expires_at = Column(DateTime(timezone=True), nullable=True)
    revoked = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class OAuthState(Base):
    __tablename__ = "oauth_states"

    state = Column(String(128), primary_key=True)
    session_id = Column(String(64), ForeignKey("app_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    used = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class ReferenceImage(Base):
    __tablename__ = "reference_images"

    id = Column(String(64), primary_key=True)
    session_id = Column(String(64), ForeignKey("app_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    file_path = Column(String(512), nullable=False)
    original_name = Column(String(255), nullable=False)
    mime_type = Column(String(64), nullable=False)
    width = Column(Integer, nullable=False, default=0)
    height = Column(Integer, nullable=False, default=0)
    face_detected = Column(Boolean, default=False, nullable=False)
    quality_json = Column(Text, nullable=False, default="{}")
    embedding = Column(LargeBinary, nullable=True)
    embedding_dim = Column(Integer, nullable=True)
    model_version = Column(String(64), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    consumed_at = Column(DateTime(timezone=True), nullable=True)
    deleted_at = Column(DateTime(timezone=True), nullable=True)


class ScanJob(Base):
    __tablename__ = "scan_jobs"

    id = Column(String(64), primary_key=True)
    session_id = Column(String(64), ForeignKey("app_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    folder_id = Column(String(128), nullable=False)
    folder_name = Column(String(255), nullable=False, default="")
    selfie_id = Column(String(64), ForeignKey("reference_images.id"), nullable=True)
    state = Column(String(32), default="pending", nullable=False, index=True)
    total_images = Column(Integer, default=0, nullable=False)
    processed_images = Column(Integer, default=0, nullable=False)
    remaining_images = Column(Integer, default=0, nullable=False)
    faces_detected = Column(Integer, default=0, nullable=False)
    matching_photos = Column(Integer, default=0, nullable=False)
    failed_images = Column(Integer, default=0, nullable=False)
    percent = Column(Float, default=0.0, nullable=False)
    message = Column(Text, nullable=True)
    next_page_token = Column(Text, nullable=True)
    task_id = Column(String(64), nullable=True)
    attempts = Column(Integer, default=0, nullable=False)
    cancelled = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    started_at = Column(DateTime(timezone=True), nullable=True)
    finished_at = Column(DateTime(timezone=True), nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=True)

    matches = relationship("MatchRecord", back_populates="job", cascade="all, delete-orphan")


class MatchRecord(Base):
    __tablename__ = "match_records"

    id = Column(String(64), primary_key=True)
    job_id = Column(String(64), ForeignKey("scan_jobs.id", ondelete="CASCADE"), nullable=False, index=True)
    session_id = Column(String(64), ForeignKey("app_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    image_id = Column(String(128), nullable=False)
    name = Column(String(512), nullable=False)
    confidence = Column(Float, nullable=False)
    modified_time = Column(String(64), nullable=True)
    file_path = Column(String(512), nullable=True)
    review_status = Column(String(16), default="pending", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    job = relationship("ScanJob", back_populates="matches")


class ProcessedImage(Base):
    __tablename__ = "processed_images"

    job_id = Column(String(64), ForeignKey("scan_jobs.id", ondelete="CASCADE"), primary_key=True)
    image_id = Column(String(128), primary_key=True)
    processed_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


Index("ix_jobs_session_state", ScanJob.session_id, ScanJob.state)
