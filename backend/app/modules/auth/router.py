import logging
import urllib.parse

from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.deps import attach_session_cookie, ensure_session_record, get_cipher, get_session_record, require_csrf
from app.core.errors import AppError, InvalidStateError
from app.core.security import TokenCipher
from app.db.models import GoogleToken, SessionRecord, utcnow
from app.db.session import get_db
from app.modules.auth import service
from app.modules.auth.schemas import AuthStatusOut

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/csrf", include_in_schema=False)
def csrf_token(session: SessionRecord = Depends(get_session_record)) -> dict:
    """Establish the server-side session and return its CSRF token."""
    return {"csrf_token": session.csrf_token}


@router.get("/status", response_model=AuthStatusOut)
def status(
    db: Session = Depends(get_db),
    session: SessionRecord = Depends(get_session_record),
    settings: Settings = Depends(get_settings),
) -> AuthStatusOut:
    record = db.get(GoogleToken, session.id)
    connected = record is not None and not record.revoked
    message = None
    if not settings.google_configured:
        message = "Google OAuth credentials are not configured on the server."
    return AuthStatusOut(
        connected=connected,
        configured=settings.google_configured,
        email=record.email if connected else None,
        message=message,
    )


@router.get("/google/start")
def google_start(
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    session, created = ensure_session_record(request, db, settings)
    try:
        state = service.create_state(db, session, settings)
        url = service.build_authorization_url(state, settings)
    except AppError:
        return RedirectResponse(
            f"{settings.frontend_url}/dashboard?error=not_configured", status_code=302
        )
    response = RedirectResponse(url, status_code=302)
    if created:
        attach_session_cookie(response, session, settings)
    logger.info("oauth_flow_started", extra={"session_id": session.id})
    return response


@router.get("/google/callback")
def google_callback(
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    cipher: TokenCipher = Depends(get_cipher),
):
    session, created = ensure_session_record(request, db, settings)
    code = request.query_params.get("code")
    state = request.query_params.get("state")
    error = request.query_params.get("error")
    if error or not code or not state:
        response = RedirectResponse(
            f"{settings.frontend_url}/dashboard?error={urllib.parse.quote(error or 'missing_parameters')}",
            status_code=302,
        )
        if created:
            attach_session_cookie(response, session, settings)
        return response

    try:
        service.validate_state(db, state, session)
        tokens = service.exchange_code(code, settings)
        email = service.fetch_email(tokens["access_token"], settings)
        service.persist_tokens(db, session, tokens, cipher, settings, email)
    except AppError as exc:
        logger.warning("oauth_callback_failed", extra={"code": exc.code, "session_id": session.id})
        response = RedirectResponse(
            f"{settings.frontend_url}/dashboard?error={urllib.parse.quote(exc.code)}", status_code=302
        )
        if created:
            attach_session_cookie(response, session, settings)
        return response

    response = RedirectResponse(f"{settings.frontend_url}/dashboard?connected=1", status_code=302)
    if created:
        attach_session_cookie(response, session, settings)
    return response


@router.post("/disconnect")
def disconnect(
    db: Session = Depends(get_db),
    session: SessionRecord = Depends(require_csrf),
    settings: Settings = Depends(get_settings),
    cipher: TokenCipher = Depends(get_cipher),
) -> dict:
    service.revoke(db, session, cipher, settings)
    return {"disconnected": True}
