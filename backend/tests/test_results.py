from datetime import timedelta

from app.core.config import get_settings
from app.db.models import MatchRecord, ScanJob, SessionRecord, utcnow
from app.db.session import SessionLocal
from tests.conftest import image_bytes

settings = get_settings()


def _seed(tmp_path):
    image_file = tmp_path / "match.jpg"
    image_file.write_bytes(image_bytes("JPEG"))
    db = SessionLocal()
    session = SessionRecord(
        id="results-session", csrf_token="csrf", image_secret="secret", expires_at=utcnow() + timedelta(days=1)
    )
    job = ScanJob(id="results-job", session_id=session.id, folder_id="f", state="completed")
    match = MatchRecord(
        id="match-1",
        job_id=job.id,
        session_id=session.id,
        image_id="img-1",
        name="photo.jpg",
        confidence=0.95,
        modified_time="2025-06-15T12:00:00",
        file_path=str(image_file),
    )
    db.add_all([session, job, match])
    db.commit()
    db.close()
    return image_file


def test_results_listing_and_short_lived_image(client, tmp_path):
    _seed(tmp_path)
    client.cookies[settings.session_cookie_name] = "results-session"
    response = client.get("/api/v1/scan/results-job/results")
    assert response.status_code == 200
    items = response.json()["items"]
    assert len(items) == 1
    assert items[0]["confidence"] == 0.95
    assert "token=" in items[0]["image_url"]

    image = client.get(f"/api/v1{items[0]['image_url']}")
    assert image.status_code == 200

    filtered = client.get("/api/v1/scan/results-job/results", params={"date_from": "2025-07-01"})
    assert filtered.json()["items"] == []


def test_review_dismiss_removes_file(client, tmp_path):
    image_file = _seed(tmp_path)
    client.cookies[settings.session_cookie_name] = "results-session"
    response = client.post(
        "/api/v1/results/match-1/review",
        json={"status": "dismissed"},
        headers={"X-CSRF-Token": "csrf"},
    )
    assert response.status_code == 200
    assert response.json()["review_status"] == "dismissed"
    assert not image_file.exists()
    assert client.get("/api/v1/results/match-1/image?token=bad").status_code == 404
