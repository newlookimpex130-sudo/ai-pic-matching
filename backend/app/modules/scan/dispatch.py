import logging
import threading

from app.core.config import Settings

logger = logging.getLogger(__name__)


def _celery_worker_available(scan_album) -> bool:  # noqa: ANN001
    """Do not enqueue work when Redis has no responsive Celery worker."""
    inspector = scan_album.app.control.inspect(timeout=1.0)
    return bool(inspector.ping())


def dispatch_scan(job_id: str, settings: Settings) -> tuple[str | None, str]:
    """Prefer a responsive Celery worker; otherwise run a local thread."""
    try:
        from app.workers.tasks import scan_album

        if not _celery_worker_available(scan_album):
            raise RuntimeError("No responsive Celery worker.")
        result = scan_album.delay(job_id)
        return str(result.id), "celery"
    except Exception as exc:  # noqa: BLE001 - broker/worker may be unavailable
        logger.warning("celery_unavailable_local_fallback", extra={"reason": type(exc).__name__})
        worker = threading.Thread(
            target=_run_in_thread, args=(job_id, settings), daemon=True, name=f"scan-{job_id}"
        )
        worker.start()
        return None, "local-thread"


def _run_in_thread(job_id: str, settings: Settings) -> None:
    from app.modules.scan.runner import run_scan

    run_scan(job_id, settings)
