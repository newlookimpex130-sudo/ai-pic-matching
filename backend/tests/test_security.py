from app.core.security import (
    TokenCipher,
    image_access_token,
    normalise_fernet_key,
    verify_image_access_token,
)


def test_encryption_roundtrip():
    cipher = TokenCipher(type("S", (), {"token_encryption_key": "a-secret-value"})())
    encrypted = cipher.encrypt("sensitive-token")
    assert encrypted != "sensitive-token"
    assert cipher.decrypt(encrypted) == "sensitive-token"


def test_fernet_key_normalisation():
    key = normalise_fernet_key("anything")
    assert len(key) == 44


def test_image_token_is_short_lived():
    token = image_access_token("m1", "s1", "secret", 300)
    assert verify_image_access_token(token, "m1", "s1", "secret")
    assert not verify_image_access_token(token, "m2", "s1", "secret")
    assert not verify_image_access_token(token, "m1", "s2", "secret")
    assert not verify_image_access_token("garbage", "m1", "s1", "secret")


def test_csrf_is_required(client, csrf):
    response = client.post("/api/v1/auth/disconnect")
    assert response.status_code == 403
    response = client.post(
        "/api/v1/auth/disconnect", headers={"X-CSRF-Token": csrf}
    )
    assert response.status_code == 200
