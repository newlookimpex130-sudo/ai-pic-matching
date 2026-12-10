import logging
import threading

from app.core.config import Settings

logger = logging.getLogger(__name__)


def dispatch_scan(job_id: str, settings: Settings) -> tuple[str | None, str]:
    """Prefer Celery; fall back to a local thread so local dev works without Redis.

    Production deployment (Render worker) always uses Celery. The fallback is
    logged explicitly and is never presented as a distributed queue.
    """
    try:
        from app.workers.tasks import scan_album

        result = scan_album.delay(job_id)
        return str(result.id), "celery"
    except Exception as exc:  # noqa: BLE001 - broker may be unavailable in dev
        logger.warning("celery_unavailable_local_fallback", extra={"reason": type(exc).__name__})
        worker = threading.Thread(
            target=_run_in_thread, args=(job_id, settings), daemon=True, name=f"scan-{job_id}"
        )
        worker.start()
        return None, "local-thread"


def _run_in_thread(job_id: str, settings: Settings) -> None:
    from app.modules.scan.runner import run_scan

    run_scan(job_id, settings)
