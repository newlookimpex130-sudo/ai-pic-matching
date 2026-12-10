import json
import logging

from fastapi import APIRouter, Depends, File, Query, Request, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.deps import get_session_record, require_csrf
from app.core.errors import NotFoundError, ValidationError
from app.core.security import image_access_token, verify_image_access_token
from app.db.models import ReferenceImage, SessionRecord, utcnow
from app.db.session import get_db
from app.modules.recognition.provider import FaceProvider
from app.modules.selfie import service
from app.modules.selfie.schemas import SelfieOut

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/selfie", tags=["selfie"])

PREVIEW_TTL_SECONDS = 900


@router.post("", response_model=SelfieOut)
async def upload_selfie(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    session: SessionRecord = Depends(require_csrf),
    settings: Settings = Depends(get_settings),
) -> SelfieOut:
    provider: FaceProvider = request.app.state.provider
    content = await file.read()
    record = service.save_selfie(db, session, settings, provider, file.filename or "selfie", content)
    token = image_access_token(record.id, session.id, session.image_secret, PREVIEW_TTL_SECONDS)
    quality = json.loads(record.quality_json)
    return SelfieOut(
        selfie_id=record.id,
        face_detected=record.face_detected,
        width=record.width,
        height=record.height,
        quality=quality,
        preview_url=f"/selfie/{record.id}/preview?token={token}",
    )


@router.get("/{selfie_id}/preview")
def preview_selfie(
    selfie_id: str,
    token: str = Query(default="", max_length=512),
    db: Session = Depends(get_db),
    session: SessionRecord = Depends(get_session_record),
) -> FileResponse:
    record = db.get(ReferenceImage, selfie_id)
    if (
        record is None
        or record.session_id != session.id
        or record.deleted_at is not None
        or not verify_image_access_token(token, selfie_id, session.id, session.image_secret, PREVIEW_TTL_SECONDS)
    ):
        raise NotFoundError("Preview is unavailable or has expired.")
    return FileResponse(record.file_path, media_type=record.mime_type, headers={"Cache-Control": "private, no-store, max-age=0"})


@router.delete("/{selfie_id}")
def remove_selfie(
    selfie_id: str,
    db: Session = Depends(get_db),
    session: SessionRecord = Depends(require_csrf),
) -> dict:
    record = db.get(ReferenceImage, selfie_id)
    if record is None or record.session_id != session.id:
        raise NotFoundError("Reference image not found.")
    service.delete_selfie(db, record)
    return {"removed": True}
