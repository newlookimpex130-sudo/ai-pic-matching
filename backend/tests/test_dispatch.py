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
