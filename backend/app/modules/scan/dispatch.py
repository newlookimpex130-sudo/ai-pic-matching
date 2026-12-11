import logging
import threading

from app.core.config import Settings

logger = logging.getLogger(__name__)
_LOCAL_SCAN_LOCK = threading.Lock()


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

    with _LOCAL_SCAN_LOCK:
        run_scan(job_id, settings)


def recover_interrupted_scans(settings: Settings) -> int:
    """Re-dispatch scans orphaned by a process restart; safe for single-instance scans."""
    from pathlib import Path

    from app.db.models import MatchRecord, ProcessedImage, ReferenceImage, ScanJob, utcnow
    from app.db.session import SessionLocal

    db = SessionLocal()
    recovered = 0
    try:
        active = ("pending", "discovering", "processing")
        jobs = db.query(ScanJob).filter(ScanJob.state.in_(active)).all()
        for job in jobs:
            for match in db.query(MatchRecord).filter(MatchRecord.job_id == job.id).all():
                if match.file_path:
                    Path(match.file_path).unlink(missing_ok=True)
                db.delete(match)
            db.query(ProcessedImage).filter(ProcessedImage.job_id == job.id).delete()
            job.state = "pending"
            job.cancelled = False
            job.total_images = 0
            job.processed_images = 0
            job.remaining_images = 0
            job.faces_detected = 0
            job.matching_photos = 0
            job.failed_images = 0
            job.percent = 0.0
            job.message = None
            job.next_page_token = None
            job.finished_at = None
            job.started_at = None

            reference = db.get(ReferenceImage, job.selfie_id) if job.selfie_id else None
            if reference is None or reference.deleted_at or not reference.embedding:
                job.state = "failed"
                job.message = "Scan interrupted and reference expired. Add a new selfie and start a new scan."
                job.finished_at = utcnow()
                db.commit()
                continue

            db.commit()
            task_id, _ = dispatch_scan(job.id, settings)
            job.task_id = task_id
            db.commit()
            recovered += 1
        return recovered
    finally:
        db.close()
