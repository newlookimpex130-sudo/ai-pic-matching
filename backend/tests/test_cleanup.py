from datetime import timedelta

import numpy as np

from app.core.config import get_settings
from app.db.models import (
    MatchRecord,
    ReferenceImage,
    ScanJob,
    SessionRecord,
    utcnow,
)
from app.db.session import SessionLocal
from app.modules.cleanup.service import cleanup_expired
from tests.conftest import image_bytes

settings = get_settings()


def test_cleanup_verifies_file_and_record_deletion(tmp_path):
    selfie_file = tmp_path / "selfie.png"
    selfie_file.write_bytes(image_bytes("PNG"))
    match_file = tmp_path / "match.jpg"
    match_file.write_bytes(image_bytes("JPEG"))

    db = SessionLocal()
    session = SessionRecord(
        id="cleanup-session",
        csrf_token="c",
        image_secret="s",
        expires_at=utcnow() + timedelta(days=1),
    )
    ref = ReferenceImage(
        id="old-selfie",
        session_id=session.id,
        file_path=str(selfie_file),
        original_name="selfie.png",
        mime_type="image/png",
        expires_at=utcnow() - timedelta(minutes=1),
        embedding=np.array([1.0], dtype=np.float32).tobytes(),
    )
    job = ScanJob(
        id="old-job",
        session_id=session.id,
        folder_id="f",
        selfie_id=ref.id,
        state="completed",
        finished_at=utcnow() - timedelta(hours=10),
    )
    match = MatchRecord(
        id="old-match",
        job_id=job.id,
        session_id=session.id,
        image_id="img",
        name="photo.jpg",
        confidence=0.9,
        file_path=str(match_file),
    )
    db.add_all([session, ref, job, match])
    db.commit()
    db.close()

    db = SessionLocal()
    stats = cleanup_expired(db, settings)
    db.close()

    assert stats["reference_images"] == 1
    assert stats["embeddings_cleared"] == 1
    assert stats["temporary_files"] == 2
    assert stats["scan_jobs"] == 1
    assert stats["match_records"] == 1
    assert stats["verification_failures"] == []
    assert not selfie_file.exists()
    assert not match_file.exists()

    db = SessionLocal()
    try:
        assert db.query(ReferenceImage).count() == 0
        assert db.query(MatchRecord).count() == 0
        assert db.query(ScanJob).count() == 0
    finally:
        db.close()


def test_expired_session_cleans_people_data(tmp_path):
    from app.modules.recognition import people

    source = tmp_path / "session-person.img"
    source.write_bytes(b"temporary")
    db = SessionLocal()
    session = SessionRecord(
        id="expired-people-session", csrf_token="c", image_secret="s",
        expires_at=utcnow() - timedelta(minutes=1),
    )
    job = ScanJob(
        id="expired-people-job", session_id=session.id, folder_id="f",
        state="completed", finished_at=utcnow(), expires_at=utcnow() + timedelta(hours=1),
    )
    db.add_all([session, job]); db.commit(); db.close()
    people.PEOPLE_SCANS[job.id] = [{"id": "person_001", "members": []}]
    people.UNDO_SCANS[job.id] = [[]]
    people.PEOPLE_FILES[job.id] = {str(source)}

    db = SessionLocal(); cleanup_expired(db, settings); db.close()

    assert not source.exists()
    assert job.id not in people.PEOPLE_SCANS
    assert job.id not in people.UNDO_SCANS
    assert job.id not in people.PEOPLE_FILES
