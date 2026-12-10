from pathlib import Path

from fastapi import APIRouter, Depends, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.deps import require_csrf, get_session_record
from app.core.errors import NotFoundError, ValidationError
from app.core.security import verify_image_access_token
from app.db.models import MatchRecord, SessionRecord, utcnow
from app.db.session import get_db
from app.modules.results.schemas import ReviewIn

router = APIRouter(prefix="/results", tags=["results"])
IMAGE_TTL_SECONDS = 300


@router.get("/{match_id}/image")
def match_image(
    match_id: str,
    token: str = Query(default="", max_length=512),
    db: Session = Depends(get_db),
    session: SessionRecord = Depends(get_session_record),
) -> FileResponse:
    match = db.get(MatchRecord, match_id)
    if (
        match is None
        or match.session_id != session.id
        or not match.file_path
        or not Path(match.file_path).is_file()
        or match.review_status == "dismissed"
        or not verify_image_access_token(token, match_id, session.id, session.image_secret, IMAGE_TTL_SECONDS)
    ):
        raise NotFoundError("Image is unavailable or its access link has expired.")
    return FileResponse(
        match.file_path,
        media_type="image/jpeg",
        headers={"Cache-Control": "private, no-store, max-age=0"},
    )


@router.post("/{match_id}/review")
def review_match(
    match_id: str,
    payload: ReviewIn,
    db: Session = Depends(get_db),
    session: SessionRecord = Depends(require_csrf),
) -> dict:
    if payload.status not in ("confirmed", "dismissed"):
        raise ValidationError("status must be 'confirmed' or 'dismissed'.")
    match = db.get(MatchRecord, match_id)
    if match is None or match.session_id != session.id:
        raise NotFoundError("Match not found.")
    match.review_status = payload.status
    db.commit()
    if payload.status == "dismissed":
        Path(match.file_path or "").unlink(missing_ok=True)
        match.file_path = None
        db.commit()
    return {"id": match.id, "review_status": match.review_status}
