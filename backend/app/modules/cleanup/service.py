import logging
from datetime import timedelta
from pathlib import Path

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.modules.recognition.people import cleanup_people
from app.db.models import (
    MatchRecord,
    OAuthState,
    ProcessedImage,
    ReferenceImage,
    ScanJob,
    SessionRecord,
    utcnow,
)

logger = logging.getLogger(__name__)

ACTIVE_STATES = ("pending", "discovering", "processing")


def cleanup_expired(db: Session, settings: Settings) -> dict:
    """Delete expired/abandoned temporary data and verify the deletion."""
    now = utcnow()
    stats = {
        "reference_images": 0,
        "embeddings_cleared": 0,
        "temporary_files": 0,
        "scan_jobs": 0,
        "match_records": 0,
        "oauth_states": 0,
        "sessions": 0,
        "verification_failures": [],
    }

    references = (
        db.query(ReferenceImage)
        .filter(
            or_(
                ReferenceImage.expires_at <= now,
                ReferenceImage.consumed_at.is_not(None),
                ReferenceImage.deleted_at.is_not(None),
            )
        )
        .all()
    )
    for ref in references:
        path = Path(ref.file_path)
        if path.exists():
            path.unlink(missing_ok=True)
            if path.exists():
                stats["verification_failures"].append(f"file:{ref.id}")
            else:
                stats["temporary_files"] += 1
        if ref.embedding is not None:
            stats["embeddings_cleared"] += 1
        ref.embedding = None
        ref.deleted_at = now
        # PostgreSQL enforces FKs; scans remain reviewable without temporary reference.
        db.query(ScanJob).filter(ScanJob.selfie_id == ref.id).update(
            {"selfie_id": None}, synchronize_session=False
        )
        db.delete(ref)
        stats["reference_images"] += 1

    gallery_cutoff = now - timedelta(minutes=settings.match_gallery_retention_minutes)
    abandoned_cutoff = now - timedelta(minutes=max(settings.reference_retention_minutes, 60))
    jobs = (
        db.query(ScanJob)
        .filter(
            or_(
                ScanJob.finished_at <= gallery_cutoff,
                ScanJob.expires_at <= now,
                (ScanJob.state.in_(ACTIVE_STATES)) & (ScanJob.created_at <= abandoned_cutoff),
            )
        )
        .all()
    )
    for job in jobs:
        matches = db.query(MatchRecord).filter(MatchRecord.job_id == job.id).all()
        for match in matches:
            if match.file_path:
                path = Path(match.file_path)
                if path.exists():
                    path.unlink(missing_ok=True)
                    if path.exists():
                        stats["verification_failures"].append(f"match-file:{match.id}")
                    else:
                        stats["temporary_files"] += 1
            db.delete(match)
            stats["match_records"] += 1
        db.query(ProcessedImage).filter(ProcessedImage.job_id == job.id).delete()
        db.delete(job)
        cleanup_people(job.id)
        stats["scan_jobs"] += 1

    states = db.query(OAuthState).filter(
        or_(OAuthState.expires_at <= now, OAuthState.used.is_(True))
    ).all()
    for state in states:
        db.delete(state)
        stats["oauth_states"] += 1

    sessions = db.query(SessionRecord).filter(SessionRecord.expires_at <= now).all()
    for session in sessions:
        session_scan_jobs = db.query(ScanJob).filter(ScanJob.session_id == session.id).all()
        for session_job in session_scan_jobs:
            cleanup_people(session_job.id)
        db.delete(session)
        stats["sessions"] += 1

    db.commit()

    # Verification pass: no DB rows may remain for the records we just removed.
    remaining_refs = db.query(ReferenceImage).filter(
        or_(
            ReferenceImage.expires_at <= now,
            ReferenceImage.consumed_at.is_not(None),
            ReferenceImage.deleted_at.is_not(None),
        )
    ).count()
    if remaining_refs:
        stats["verification_failures"].append(f"db-references:{remaining_refs}")
    logger.info("cleanup_completed", extra=stats)
    return stats
