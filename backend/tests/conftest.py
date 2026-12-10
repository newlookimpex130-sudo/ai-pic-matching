import os
import tempfile

_tmp_root = tempfile.mkdtemp(prefix="apf-tests-")
os.environ.setdefault("DATABASE_URL", f"sqlite:///{os.path.join(_tmp_root, 'test.db')}")
os.environ.setdefault("TEMP_DIR", os.path.join(_tmp_root, "tmp"))
os.environ.setdefault("TOKEN_ENCRYPTION_KEY", "unit-test-key-not-for-production")
os.environ.setdefault("FACE_PROVIDER", "mock")
os.environ.setdefault("GOOGLE_CLIENT_ID", "test-client-id")
os.environ.setdefault("GOOGLE_CLIENT_SECRET", "test-client-secret")
os.environ.setdefault("GOOGLE_REDIRECT_URI", "http://127.0.0.1:8000/api/v1/auth/google/callback")
os.environ.setdefault("SESSION_COOKIE_SECURE", "false")
os.environ.setdefault("CELERY_BROKER_URL", "memory://")
os.environ.setdefault("CELERY_RESULT_BACKEND", "cache+memory://")

import io

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.core.config import get_settings
from app.db.base import Base
from app.db.session import engine, init_db
import app.db.models  # noqa: F401 - register tables on Base.metadata
from app.modules.recognition.mock_provider import MockProvider

get_settings.cache_clear()
settings = get_settings()
settings.temp_path
init_db()


@pytest.fixture(autouse=True)
def clean_database():
    with engine.begin() as conn:
        for table in reversed(Base.metadata.sorted_tables):
            conn.execute(table.delete())
    yield


@pytest.fixture
def client():
    from app.main import app

    app.state.provider = MockProvider()
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def csrf(client):
    response = client.get("/api/v1/csrf")
    assert response.status_code == 200
    return response.json()["csrf_token"]


@pytest.fixture
def mock_provider():
    return MockProvider(vector=np.array([1.0, 0.0], dtype=np.float32))


def image_bytes(fmt: str = "PNG", size=(200, 200)) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", size, (130, 140, 150)).save(buffer, format=fmt)
    return buffer.getvalue()
