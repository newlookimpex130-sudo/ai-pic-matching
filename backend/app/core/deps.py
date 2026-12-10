from datetime import datetime, timedelta, timezone

from fastapi import Depends, Request, Response
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.core.security import TokenCipher, new_session_id, new_token, secure_equal
from app.db.models import SessionRecord, utcnow
from app.db.session import get_db


def _as_aware(value: object) -> datetime:
    if getattr(value, "tzinfo", None) is None:
        return value.replace(tzinfo=timezone.utc)  # type: ignore[union-attr]
    return value  # type: ignore[return-value]


def get_cipher(settings: Settings = Depends(get_settings)) -> TokenCipher:
    return TokenCipher(settings)


def get_provider(request: Request):
    from app.modules.recognition.provider import FaceProvider

    return getattr(request.app.state, "provider", None) or None


def get_session_record(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> SessionRecord:
    sid = request.cookies.get(settings.session_cookie_name)
    record = db.get(SessionRecord, sid) if sid else None
    if record is None or _as_aware(record.expires_at) <= utcnow():
        record = SessionRecord(
            id=new_session_id(),
            csrf_token=new_token(),
            image_secret=new_token(),
            expires_at=utcnow() + timedelta(seconds=settings.session_max_age_seconds),
        )
        db.add(record)
        db.commit()
        response.set_cookie(
            key=settings.session_cookie_name,
            value=record.id,
            max_age=settings.session_max_age_seconds,
            httponly=True,
            secure=settings.session_cookie_secure,
            samesite="lax",
            path="/",
        )
    return record


def ensure_session_record(
    request: Request, db: Session, settings: Settings
) -> tuple[SessionRecord, bool]:
    """Return (session, created_now). Used where a redirect must set the cookie itself."""
    sid = request.cookies.get(settings.session_cookie_name)
    record = db.get(SessionRecord, sid) if sid else None
    if record is not None and _as_aware(record.expires_at) <= utcnow():
        record = None
    if record is None:
        record = SessionRecord(
            id=new_session_id(),
            csrf_token=new_token(),
            image_secret=new_token(),
            expires_at=utcnow() + timedelta(seconds=settings.session_max_age_seconds),
        )
        db.add(record)
        db.commit()
        return record, True
    return record, False


def attach_session_cookie(response: Response, record: SessionRecord, settings: Settings) -> None:
    response.set_cookie(
        key=settings.session_cookie_name,
        value=record.id,
        max_age=settings.session_max_age_seconds,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="lax",
        path="/",
    )


def require_csrf(
    request: Request,
    record: SessionRecord = Depends(get_session_record),
) -> SessionRecord:
    supplied = request.headers.get("X-CSRF-Token", "")
    if not supplied or not secure_equal(supplied, record.csrf_token):
        raise AppError("Invalid or missing CSRF token.", status_code=403, code="csrf_failed")
    return record
