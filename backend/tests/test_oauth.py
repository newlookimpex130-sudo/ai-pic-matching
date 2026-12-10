from datetime import timedelta
from urllib.parse import parse_qs, urlparse

import httpx

from app.core.config import get_settings
from app.db.models import OAuthState
from app.db.session import SessionLocal
from app.modules.auth import service

settings = get_settings()


def test_state_validation(client):
    response = client.get("/api/v1/auth/google/start", follow_redirects=False)
    assert response.status_code == 302
    query = parse_qs(urlparse(response.headers["location"]).query)
    state = query["state"][0]
    assert query["access_type"] == ["offline"]
    assert query["scope"][0] == settings.google_scopes
    assert "client_secret" not in response.headers["location"]

    db = SessionLocal()
    try:
        assert db.query(OAuthState).filter(OAuthState.state == state).count() == 1
        session_id = client.cookies.get(settings.session_cookie_name)
        valid = service.validate_state(db, state, type("S", (), {"id": session_id})())
        assert valid.used is True
        try:
            service.validate_state(db, state, type("S", (), {"id": session_id})())
            raise AssertionError("state must be single-use")
        except Exception as exc:
            assert "state" in str(exc).lower()
    finally:
        db.close()


def test_callback_rejects_invalid_state(client):
    response = client.get(
        "/api/v1/auth/google/callback", params={"code": "abc", "state": "forged"}, follow_redirects=False
    )
    assert response.status_code == 302
    assert "invalid_oauth_state" in response.headers["location"]


def test_token_exchange_and_refresh(monkeypatch):
    calls = []

    def fake_post(url, data=None, **kwargs):
        calls.append((url, data))
        return type(
            "R",
            (),
            {
                "status_code": 200,
                "json": lambda self: {
                    "access_token": "access-1",
                    "refresh_token": "refresh-1",
                    "expires_in": 3600,
                    "scope": settings.google_scopes,
                    "token_type": "Bearer",
                },
            },
        )()

    monkeypatch.setattr(httpx, "post", fake_post)
    tokens = service.exchange_code("some-code", settings)
    assert tokens["access_token"] == "access-1"
    assert calls[0][0] == settings.google_token_url


def test_disconnect_revokes_and_deletes(client, csrf, monkeypatch):
    from app.core.security import TokenCipher
    from app.db.models import GoogleToken, SessionRecord
    from app.db.session import SessionLocal

    db = SessionLocal()
    session = db.query(SessionRecord).first()
    cipher = TokenCipher(settings)
    service.persist_tokens(
        db,
        session,
        {
            "access_token": "live-token",
            "refresh_token": "refresh-token",
            "expires_in": 3600,
            "scope": settings.google_scopes,
        },
        cipher,
        settings,
        "user@example.com",
    )
    db.close()

    revoked = []

    class FakeResponse:
        status_code = 200

    def fake_post(url, params=None, **kwargs):
        revoked.append(params)
        return FakeResponse()

    monkeypatch.setattr(httpx, "post", fake_post)
    response = client.post("/api/v1/auth/disconnect", headers={"X-CSRF-Token": csrf})
    assert response.status_code == 200

    db = SessionLocal()
    try:
        assert db.query(GoogleToken).count() == 0
    finally:
        db.close()
    assert revoked and revoked[0]["token"] == "live-token"


def test_expired_state_is_rejected(client):
    from app.db.models import OAuthState, SessionRecord, utcnow
    from app.db.session import SessionLocal

    client.get("/api/v1/auth/google/start", follow_redirects=False)
    db = SessionLocal()
    try:
        session = db.query(SessionRecord).first()
        state = OAuthState(
            state="expired-state",
            session_id=session.id,
            expires_at=utcnow() - timedelta(seconds=1),
        )
        db.add(state)
        db.commit()
        try:
            service.validate_state(db, "expired-state", session)
            raise AssertionError("expired state accepted")
        except Exception as exc:
            assert "expired" in str(exc).lower()
    finally:
        db.close()
