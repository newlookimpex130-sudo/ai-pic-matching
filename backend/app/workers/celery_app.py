from celery import Celery

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "ai_photo_finder",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)
celery_app.conf.update(
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_default_retry_delay=2,
    task_track_started=True,
    timezone="UTC",
    enable_utc=True,
    beat_schedule={
        "cleanup-temporary-data-every-15-minutes": {
            "task": "apf.cleanup",
            "schedule": 900.0,
        }
    },
)
