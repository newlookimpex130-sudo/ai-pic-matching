from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.deps import get_cipher, get_session_record
from app.core.errors import NotConnectedError
from app.core.security import TokenCipher
from app.db.models import GoogleToken, SessionRecord
from app.db.session import get_db
from app.modules.drive import service
from app.modules.drive.schemas import FolderLinkIn, FolderOut, ImageOut, PageOut

router = APIRouter(prefix="/drive", tags=["drive"])


def _require_connection(db: Session, session: SessionRecord) -> None:
    record = db.get(GoogleToken, session.id)
    if record is None or record.revoked:
        raise NotConnectedError("Connect Google Drive first.")


@router.post("/folders/validate", response_model=FolderOut)
def validate_folder(
    payload: FolderLinkIn,
    db: Session = Depends(get_db),
    session: SessionRecord = Depends(get_session_record),
    cipher: TokenCipher = Depends(get_cipher),
    settings: Settings = Depends(get_settings),
) -> FolderOut:
    _require_connection(db, session)
    return FolderOut(**service.validate_folder(db, session, cipher, settings, payload.link))


@router.get("/folders", response_model=PageOut)
def folders(
    parent_id: str = Query(default="root", max_length=256),
    page_token: str | None = Query(default=None, max_length=2048),
    db: Session = Depends(get_db),
    session: SessionRecord = Depends(get_session_record),
    cipher: TokenCipher = Depends(get_cipher),
    settings: Settings = Depends(get_settings),
) -> PageOut:
    _require_connection(db, session)
    result = service.list_folders(db, session, cipher, settings, parent_id, page_token)
    return PageOut(items=[FolderOut(**f) for f in result["items"]], next_page_token=result["next_page_token"])


@router.get("/folders/{folder_id}/images", response_model=PageOut)
def images(
    folder_id: str,
    page_token: str | None = Query(default=None, max_length=2048),
    db: Session = Depends(get_db),
    session: SessionRecord = Depends(get_session_record),
    cipher: TokenCipher = Depends(get_cipher),
    settings: Settings = Depends(get_settings),
) -> PageOut:
    _require_connection(db, session)
    result = service.list_images(db, session, cipher, settings, folder_id, page_token)
    return PageOut(items=[ImageOut(**i) for i in result["items"]], next_page_token=result["next_page_token"])
