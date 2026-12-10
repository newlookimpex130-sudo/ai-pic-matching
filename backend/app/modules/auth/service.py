import logging
import urllib.parse
from datetime import datetime, timedelta, timezone

import httpx
from google.auth.transport.requests import Request as GoogleAuthRequest
from google.oauth2.credentials import Credentials
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import ConfigurationError, InvalidStateError, NotConnectedError
from app.core.security import TokenCipher, new_token
from app.db.models import GoogleToken, OAuthState, SessionRecord, utcnow

logger = logging.getLogger(__name__)


def _as_aware(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


def create_state(db: Session, session: SessionRecord, settings: Settings) -> str:
    state = new_token()
    db.add(
        OAuthState(
            state=state,
            session_id=session.id,
            expires_at=utcnow() + timedelta(seconds=settings.oauth_state_ttl_seconds),
        )
    )
    db.commit()
    return state


def validate_state(db: Session, state: str, session: SessionRecord) -> OAuthState:
    record = db.get(OAuthState, state)
    if (
        record is None
        or record.session_id != session.id
        or record.used
        or _as_aware(record.expires_at) <= utcnow()
    ):
        raise InvalidStateError("Invalid, expired or already used OAuth state.")
    record.used = True
    db.commit()
    return record


def build_authorization_url(state: str, settings: Settings) -> str:
    if not settings.google_configured:
        raise ConfigurationError("Google OAuth credentials are not configured on the server.")
    params = {
        "client_id": settings.google_client_id,
        "redirect_uri": settings.google_redirect_uri,
        "response_type": "code",
        "scope": settings.google_scopes,
        "state": state,
        "access_type": "offline",
        "prompt": "consent",
        "include_granted_scopes": "true",
    }
    return f"{settings.google_auth_url}?{urllib.parse.urlencode(params)}"


def exchange_code(code: str, settings: Settings) -> dict:
    if not settings.google_configured:
        raise ConfigurationError("Google OAuth credentials are not configured on the server.")
    try:
        response = httpx.post(
            settings.google_token_url,
            data={
                "code": code,
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "redirect_uri": settings.google_redirect_uri,
                "grant_type": "authorization_code",
            },
            timeout=15.0,
        )
    except httpx.HTTPError as exc:
        raise AppErrorLike("Token exchange failed.") from exc
    if response.status_code >= 400:
        logger.warning("oauth_token_exchange_failed", extra={"status": response.status_code})
        raise InvalidStateError("Google rejected the authorization code.")
    data = response.json()
    if not data.get("access_token"):
        raise InvalidStateError("Google did not return an access token.")
    return data


class AppErrorLike(InvalidStateError):
    """Local marker so transport errors keep the same public contract."""


def fetch_email(access_token: str, settings: Settings) -> str | None:
    try:
        response = httpx.get(
            settings.google_userinfo_url,
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=10.0,
        )
        if response.status_code == 200:
            return response.json().get("email")
    except httpx.HTTPError:
        logger.warning("google_userinfo_unavailable")
    return None


def persist_tokens(
    db: Session,
    session: SessionRecord,
    tokens: dict,
    cipher: TokenCipher,
    settings: Settings,
    email: str | None = None,
) -> GoogleToken:
    expires_at = None
    if tokens.get("expires_in") is not None:
        expires_at = utcnow() + timedelta(seconds=int(tokens["expires_in"]))
    record = db.get(GoogleToken, session.id)
    if record is None:
        record = GoogleToken(session_id=session.id, scopes=settings.google_scopes)
        db.add(record)
    record.email = email or record.email
    record.scopes = tokens.get("scope", settings.google_scopes)
    record.access_token_enc = cipher.encrypt(tokens["access_token"])
    if tokens.get("refresh_token"):
        record.refresh_token_enc = cipher.encrypt(tokens["refresh_token"])
    record.token_type = tokens.get("token_type", "Bearer")
    record.expires_at = expires_at
    record.revoked = False
    db.commit()
    logger.info("google_tokens_stored", extra={"session_id": session.id})
    return record


def get_credentials(
    db: Session,
    session: SessionRecord,
    cipher: TokenCipher,
    settings: Settings,
) -> Credentials:
    record = db.get(GoogleToken, session.id)
    if record is None or record.revoked or not record.refresh_token_enc:
        raise NotConnectedError("Google Drive is not connected for this session.")
    access_token = cipher.decrypt(record.access_token_enc)
    refresh_token = cipher.decrypt(record.refresh_token_enc)
    credentials = Credentials(
        token=access_token,
        refresh_token=refresh_token,
        token_uri=settings.google_token_url,
        client_id=settings.google_client_id,
        client_secret=settings.google_client_secret,
        scopes=record.scopes.split() if record.scopes else None,
    )
    expiry = _as_aware(record.expires_at)
    if expiry is not None:
        # google-auth expects a naive UTC expiry, not a timezone-aware one.
        credentials.expiry = expiry.astimezone(timezone.utc).replace(tzinfo=None)
    if credentials.expired and credentials.refresh_token:
        credentials.refresh(GoogleAuthRequest())
        record.access_token_enc = cipher.encrypt(credentials.token)
        if credentials.refresh_token and credentials.refresh_token != refresh_token:
            record.refresh_token_enc = cipher.encrypt(credentials.refresh_token)
        record.expires_at = _as_aware(credentials.expiry)
        db.commit()
        logger.info("google_token_refreshed", extra={"session_id": session.id})
    return credentials


def revoke(db: Session, session: SessionRecord, cipher: TokenCipher, settings: Settings) -> bool:
    record = db.get(GoogleToken, session.id)
    if record is None:
        return False
    token = None
    try:
        token = cipher.decrypt(record.access_token_enc)
    except ValueError:
        pass
    revoked = False
    if token:
        try:
            response = httpx.post(
                settings.google_revoke_url,
                params={"token": token},
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                timeout=10.0,
            )
            revoked = response.status_code < 400
        except httpx.HTTPError:
            logger.warning("google_revoke_request_failed")
    db.delete(record)
    db.commit()
    logger.info("google_connection_removed", extra={"session_id": session.id, "revoked_upstream": revoked})
    return revoked
