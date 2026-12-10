from celery import shared_task

from app.core.config import get_settings
from app.modules.scan.runner import run_scan


@shared_task(name="apf.scan_album", bind=True, acks_late=True)
def scan_album(self, job_id: str) -> dict:  # noqa: ANN001
    """Celery entry point. Progress lives in the database, not in Celery state."""
    self.update_state(state="STARTED", meta={"job_id": job_id})
    return run_scan(job_id, get_settings())


@shared_task(name="apf.cleanup")
def cleanup_task() -> dict:
    from app.core.config import get_settings
    from app.db.session import SessionLocal
    from app.modules.cleanup.service import cleanup_expired

    db = SessionLocal()
    try:
        return cleanup_expired(db, get_settings())
    finally:
        db.close()
