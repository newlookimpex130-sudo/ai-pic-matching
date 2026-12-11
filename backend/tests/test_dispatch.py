from app.modules.scan import dispatch


def test_dispatch_uses_local_thread_when_no_celery_worker(monkeypatch):
    from app.workers import tasks

    class Inspector:
        def ping(self):
            return {}

    class Control:
        def inspect(self, timeout):
            assert timeout == 1.0
            return Inspector()

    class App:
        control = Control()

    class FakeScan:
        app = App()
        delay_called = False

        def delay(self, job_id):
            self.delay_called = True

    fake_scan = FakeScan()
    monkeypatch.setattr(tasks, "scan_album", fake_scan)

    class FakeThread:
        started = False

        def __init__(self, *args, **kwargs):
            pass

        def start(self):
            type(self).started = True

    monkeypatch.setattr(dispatch.threading, "Thread", FakeThread)

    task_id, mode = dispatch.dispatch_scan("job-1", None)

    assert task_id is None
    assert mode == "local-thread"
    assert FakeThread.started is True
    assert fake_scan.delay_called is False


def test_celery_worker_available_requires_ping_response():
    class Inspector:
        def __init__(self, response):
            self.response = response

        def ping(self):
            return self.response

    class Control:
        def __init__(self, response):
            self.response = response

        def inspect(self, timeout):
            return Inspector(self.response)

    class FakeScan:
        def __init__(self, response):
            self.app = type("App", (), {"control": Control(response)})()

    assert dispatch._celery_worker_available(FakeScan({})) is False
    assert dispatch._celery_worker_available(FakeScan({"worker@1": {"ok": "pong"}})) is True


def test_recover_interrupted_scan_resets_partials_and_redispatches(tmp_path, monkeypatch):
    from app.core.config import get_settings
    from app.db.models import MatchRecord, ProcessedImage, ScanJob
    from app.db.session import SessionLocal
    from tests.test_scan import _seed

    _seed(tmp_path)
    partial = tmp_path / "partial.img"
    partial.write_bytes(b"partial")

    db = SessionLocal()
    job = db.get(ScanJob, "job-1")
    job.state = "processing"
    job.total_images = 5
    job.processed_images = 2
    job.faces_detected = 1
    job.matching_photos = 1
    db.add(MatchRecord(
        id="partial-match", job_id=job.id, session_id=job.session_id,
        image_id="partial-image", name="partial.jpg", confidence=0.5, file_path=str(partial),
    ))
    db.add(ProcessedImage(job_id=job.id, image_id="partial-image"))
    db.commit()
    db.close()

    calls = []
    monkeypatch.setattr(dispatch, "dispatch_scan", lambda job_id, settings: calls.append(job_id) or (None, "local-thread"))

    recovered = dispatch.recover_interrupted_scans(get_settings())

    assert recovered == 1
    assert calls == ["job-1"]
    assert not partial.exists()
    db = SessionLocal()
    job = db.get(ScanJob, "job-1")
    assert job.state == "pending"
    assert job.total_images == job.processed_images == job.faces_detected == job.matching_photos == 0
    assert db.query(MatchRecord).filter(MatchRecord.job_id == job.id).count() == 0
    assert db.query(ProcessedImage).filter(ProcessedImage.job_id == job.id).count() == 0
    db.close()
