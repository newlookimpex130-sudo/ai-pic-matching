from pathlib import Path

from tests.conftest import image_bytes


def test_selfie_upload_preview_and_delete(client, csrf):
    response = client.post(
        "/api/v1/selfie",
        headers={"X-CSRF-Token": csrf},
        files={"file": ("selfie.png", image_bytes("PNG"), "image/png")},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["face_detected"] is True
    assert body["width"] == 200

    preview_path = f"/api/v1{body['preview_url']}"
    preview = client.get(preview_path)
    assert preview.status_code == 200
    assert preview.headers["cache-control"].startswith("private, no-store")

    removed = client.delete(f"/api/v1/selfie/{body['selfie_id']}", headers={"X-CSRF-Token": csrf})
    assert removed.status_code == 200
    assert client.get(preview_path).status_code == 404


def test_selfie_rejects_unsupported_file(client, csrf):
    response = client.post(
        "/api/v1/selfie",
        headers={"X-CSRF-Token": csrf},
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert response.status_code == 422


def test_selfie_rejects_empty_file(client, csrf):
    response = client.post(
        "/api/v1/selfie",
        headers={"X-CSRF-Token": csrf},
        files={"file": ("empty.png", b"", "image/png")},
    )
    assert response.status_code == 422


def test_no_face_detected(client, csrf):
    from app.modules.recognition.mock_provider import MockProvider
    import numpy as np

    client.app.state.provider = MockProvider(face_count=0)
    response = client.post(
        "/api/v1/selfie",
        headers={"X-CSRF-Token": csrf},
        files={"file": ("selfie.jpg", image_bytes("JPEG"), "image/jpeg")},
    )
    assert response.status_code == 200
    assert response.json()["face_detected"] is False
