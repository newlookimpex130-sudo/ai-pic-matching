from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore", case_sensitive=False
    )

    environment: str = "development"
    backend_url: str = "http://127.0.0.1:8000"
    frontend_url: str = "http://127.0.0.1:3000"

    database_url: str = "sqlite:///./data/app.db"

    token_encryption_key: str = ""
    session_cookie_name: str = "apf_session"
    session_cookie_secure: bool = False
    session_max_age_seconds: int = 86400
    cors_origins: str = "http://127.0.0.1:3000,http://localhost:3000"

    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = "http://127.0.0.1:8000/api/v1/auth/google/callback"
    google_scopes: str = "openid email https://www.googleapis.com/auth/drive.readonly"
    google_auth_url: str = "https://accounts.google.com/o/oauth2/v2/auth"
    google_token_url: str = "https://oauth2.googleapis.com/token"
    google_revoke_url: str = "https://oauth2.googleapis.com/revoke"
    google_userinfo_url: str = "https://openidconnect.googleapis.com/v1/userinfo"
    oauth_state_ttl_seconds: int = 600

    temp_dir: str = "./data/tmp"
    max_upload_bytes: int = 25 * 1024 * 1024
    max_image_bytes: int = 30 * 1024 * 1024
    retry_max_attempts: int = 3

    reference_retention_minutes: int = 60
    match_gallery_retention_minutes: int = 120

    face_provider: str = "auto"
    match_threshold: float = 0.60
    dlib_model_path: str = ""
    dlib_landmarks_path: str = ""
    sface_detector_path: str = ""
    sface_model_path: str = ""

    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/1"

    @field_validator("google_scopes")
    @classmethod
    def _scopes(cls, v: str) -> str:
        parts = [s for s in v.replace(",", " ").split() if s]
        return " ".join(dict.fromkeys(parts))

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def google_configured(self) -> bool:
        return bool(self.google_client_id and self.google_client_secret)

    @property
    def temp_path(self) -> Path:
        p = Path(self.temp_dir)
        p.mkdir(parents=True, exist_ok=True)
        return p


@lru_cache
def get_settings() -> Settings:
    return Settings()
