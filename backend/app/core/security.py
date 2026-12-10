import base64
import hashlib
import hmac
import secrets
from datetime import timedelta

from cryptography.fernet import Fernet, InvalidToken
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from app.core.config import Settings


def normalise_fernet_key(raw: str) -> bytes:
    """Accept a real Fernet key, or derive a stable key from any secret string."""
    if raw:
        try:
            key = raw.encode() if isinstance(raw, str) else raw
            Fernet(key)
            return key
        except Exception:
            digest = hashlib.sha256(raw.encode("utf-8")).digest()
            return base64.urlsafe_b64encode(digest)
    return Fernet.generate_key()


class TokenCipher:
    def __init__(self, settings: Settings):
        self._fernet = Fernet(normalise_fernet_key(settings.token_encryption_key))
        self._ephemeral = not bool(settings.token_encryption_key)

    @property
    def using_ephemeral_key(self) -> bool:
        return self._ephemeral

    def encrypt(self, value: str) -> str:
        return self._fernet.encrypt(value.encode("utf-8")).decode("ascii")

    def decrypt(self, value: str) -> str:
        try:
            return self._fernet.decrypt(value.encode("ascii")).decode("utf-8")
        except (InvalidToken, ValueError) as exc:
            raise ValueError("Stored token could not be decrypted.") from exc


def new_session_id() -> str:
    return secrets.token_urlsafe(32)


def new_token() -> str:
    return secrets.token_urlsafe(32)


def secure_equal(a: str, b: str) -> bool:
    return hmac.compare_digest(a.encode("utf-8"), b.encode("utf-8"))


def image_access_token(match_id: str, session_id: str, secret: str, max_age_seconds: int = 300) -> str:
    signer = URLSafeTimedSerializer(secret, salt="apf-image-access")
    return signer.dumps({"match_id": match_id, "session_id": session_id})


def verify_image_access_token(
    token: str, match_id: str, session_id: str, secret: str, max_age_seconds: int = 300
) -> bool:
    signer = URLSafeTimedSerializer(secret, salt="apf-image-access")
    try:
        data = signer.loads(token, max_age=max_age_seconds)
    except (BadSignature, SignatureExpired):
        return False
    return data.get("match_id") == match_id and data.get("session_id") == session_id


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()
