import numpy as np

from app.core.config import get_settings
from app.core.security import TokenCipher
from app.db.models import (
    GoogleToken,
    MatchRecord,
    ReferenceImage,
    ScanJob,
    SessionRecord,
    utcnow,
)
from app.db.session import SessionLocal
from app.modules.auth.service import persist_tokens
from app.modules.recognition.mock_provider import MockProvider
from app.modules.scan import runner
from app.modules.scan.runner import run_scan
from datetime import timedelta
from tests.conftest import image_bytes

settings = get_settings()


def _seed(tmp_path, *, count=2, pages=None):
    db = SessionLocal()
    session = SessionRecord(
        id="test-session",
        csrf_token="csrf",
        image_secret="image-secret",
        expires_at=utcnow() + timedelta(days=1),
    )
    db.add(session)
    db.commit()
    persist_tokens(
        db,
        session,
        {"access_token": "a", "refresh_token": "r", "expires_in": 3600, "scope": settings.google_scopes},
        TokenCipher(settings),
        settings,
        "user@example.com",
    )
    selfie_path = tmp_path / "selfie.png"
    selfie_path.write_bytes(image_bytes("PNG"))
    reference = ReferenceImage(
        id="selfie-1",
        session_id=session.id,
        file_path=str(selfie_path),
        original_name="selfie.png",
        mime_type="image/png",
        width=200,
        height=200,
        face_detected=True,
        quality_json='{"passed": true, "issues": []}',
        embedding=np.array([1.0, 0.0], dtype=np.float32).tobytes(),
        embedding_dim=2,
        model_version="mock-1.0",
        expires_at=utcnow() + timedelta(minutes=60),
    )
    db.add(reference)
    job = ScanJob(id="job-1", session_id=session.id, folder_id="folder-1", folder_name="Album", selfie_id=reference.id)
    db.add(job)
    db.commit()
    db.close()

    if pages is None:
        pages = [[{"id": f"image-{i}", "name": f"photo-{i}.jpg", "mimeType": "image/jpeg"} for i in range(count)]]
    return pages


def _mock_drive(monkeypatch, tmp_path, pages):
    state = {"pages": list(pages)}

    def fake_list(db, session, cipher, settings_, folder_id, page_token=None, page_size=100):
        page = state["pages"].pop(0) if state["pages"] else {"files": []}
        return {"items": page, "next_page_token": "next" if state["pages"] else None}

    def fake_download(db, session, cipher, settings_, file_id, destination, max_bytes):
        destination.write_bytes(image_bytes("JPEG"))
        return destination.stat().st_size

    monkeypatch.setattr(runner.drive_service, "list_images", fake_list)
    monkeypatch.setattr(runner.drive_service, "download_image", fake_download)
    monkeypatch.setattr(runner, "build_provider", lambda s: MockProvider(vector=np.array([1.0, 0.0], dtype=np.float32)))


def test_scan_completes_with_real_progress(tmp_path, monkeypatch):
    pages = _seed(tmp_path, count=5)
    _mock_drive(monkeypatch, tmp_path, pages)
    result = run_scan("job-1", settings)
    assert result["state"] == "completed"
    db = SessionLocal()
    try:
        job = db.get(ScanJob, "job-1")
        assert job.total_images == 5
        assert job.processed_images == 5
        assert job.remaining_images == 0
        assert job.percent == 100.0
        assert job.matching_photos == 5
        assert job.faces_detected == 5
        assert job.state in ("completed", "partially_completed")
        assert db.query(MatchRecord).filter(MatchRecord.job_id == job.id).count() == 5
    finally:
        db.close()


def test_large_album_pagination(tmp_path, monkeypatch):
    pages = [
        [{"id": f"p{i}-{j}", "name": f"p{i}-{j}.jpg"} for j in range(100)]
        for i in range(3)
    ]
    _seed(tmp_path, pages=pages)
    _mock_drive(monkeypatch, tmp_path, pages)
    result = run_scan("job-1", settings)
    db = SessionLocal()
    try:
        job = db.get(ScanJob, "job-1")
        assert job.total_images == 300
        assert job.processed_images == 300
    finally:
        db.close()
    assert result["state"] in ("completed", "partially_completed")


def test_cancellation(tmp_path, monkeypatch):
    pages = _seed(tmp_path, count=3)
    _mock_drive(monkeypatch, tmp_path, pages)
    db = SessionLocal()
    job = db.get(ScanJob, "job-1")
    job.cancelled = True
    db.commit()
    db.close()
    result = run_scan("job-1", settings)
    assert result["state"] == "cancelled"
    db = SessionLocal()
    try:
        assert db.get(ScanJob, "job-1").matching_photos == 0
    finally:
        db.close()


def test_retry_resets_job(client, csrf, tmp_path, monkeypatch):
    pages = _seed(tmp_path, count=1)
    db = SessionLocal()
    job = db.get(ScanJob, "job-1")
    job.state = "failed"
    job.processed_images = 1
    job.total_images = 1
    job.failed_images = 1
    db.commit()
    db.close()
    monkeypatch.setattr("app.modules.scan.dispatch.dispatch_scan", lambda *a: (None, "test"))
    client.cookies[settings.session_cookie_name] = "test-session"
    response = client.post("/api/v1/scan/job-1/retry", headers={"X-CSRF-Token": "csrf"})
    assert response.status_code == 200, response.text
    db = SessionLocal()
    try:
        job = db.get(ScanJob, "job-1")
        assert job.state == "pending"
        assert job.processed_images == 0
        assert job.failed_images == 0
    finally:
        db.close()
