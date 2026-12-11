import logging
import re
import time
from datetime import timedelta

from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.errors import RateLimitedError
from app.core.security import TokenCipher
from app.db.models import (
    MatchRecord,
    ReferenceImage,
    ScanJob,
    SessionRecord,
    utcnow,
)
from app.db.session import SessionLocal
from app.modules.drive import service as drive_service
from app.modules.recognition.factory import build_provider
from app.modules.recognition.multi_matching import compare_image_multi
from app.modules.recognition.people import PEOPLE_FILES, PEOPLE_SCANS, build_people_clusters
from app.modules.recognition.service import bytes_to_embedding, load_image
from app.modules.selfie.service import delete_selfie

logger = logging.getLogger(__name__)

SAFE_ID = re.compile(r"[^A-Za-z0-9_-]")


def progress_fields(job: ScanJob) -> dict:
    total = max(job.total_images, 0)
    processed = min(job.processed_images, total) if total else job.processed_images
    percent = round((processed / total) * 100, 2) if total else 0.0
    return {
        "total_images": total,
        "processed_images": processed,
        "remaining_images": max(total - processed, 0),
        "percent": percent,
    }


def run_scan(job_id: str, settings: Settings | None = None) -> dict:
    settings = settings or get_settings()
    db: Session = SessionLocal()
    job = db.get(ScanJob, job_id)
    if job is None:
        db.close()
        return {"job_id": job_id, "state": "not_found"}
    if job.state != "pending":
        db.close()
        return {"job_id": job_id, "state": job.state}

    try:
        provider = build_provider(settings)
        cipher = TokenCipher(settings)
        session = db.get(SessionRecord, job.session_id)
        reference = db.get(ReferenceImage, job.selfie_id)
        embedding = bytes_to_embedding(reference.embedding) if reference and not reference.deleted_at else None
        if session is None or embedding is None or embedding.size == 0:
            job.state = "failed"
            job.message = "Reference selfie is no longer available. Add a new selfie and start a new scan."
            job.finished_at = utcnow()
            db.commit()
            return {"job_id": job_id, "state": "failed"}

        job.state = "discovering"
        job.started_at = utcnow()
        job.attempts = 0
        db.commit()

        page_token = job.next_page_token
        rate_limit_hits = 0
        fatal = False
        scan_faces: list[dict] = []

        while True:
            db.refresh(job)
            if job.cancelled:
                break
            try:
                page = drive_service.list_images(
                    db, session, cipher, settings, job.folder_id, page_token, page_size=100
                )
            except RateLimitedError:
                rate_limit_hits += 1
                if rate_limit_hits > settings.retry_max_attempts:
                    job.state = "partially_completed"
                    job.message = "Google Drive rate limited the scan. Retry to continue."
                    fatal = True
                    break
                delay = min(2 ** rate_limit_hits, 30)
                job.message = f"Rate limited by Google Drive. Retrying in {delay}s."
                db.commit()
                time.sleep(delay)
                continue
            except Exception as exc:  # noqa: BLE001 - backend errors are reported, never leaked
                logger.error("drive_list_failed", extra={"job_id": job_id, "error": type(exc).__name__})
                job.state = "failed"
                job.message = "The album could not be listed with the current Google connection."
                fatal = True
                break

            rate_limit_hits = 0
            job.state = "processing"
            job.total_images += len(page.get("items", []))
            db.commit()

            for item in page.get("items", []):
                db.refresh(job)
                if job.cancelled:
                    break
                _process_image(db, job, session, cipher, settings, provider, item, embedding, scan_faces)

            db.refresh(job)
            page_token = page.get("next_page_token")
            job.next_page_token = page_token
            job.processed_images = job.total_images
            db.commit()
            if fatal or job.cancelled or not page_token:
                break

        db.refresh(job)
        job.processed_images = job.total_images
        job.remaining_images = 0
        job.percent = 100.0 if job.total_images else 100.0
        job.finished_at = utcnow()
        job.next_page_token = None
        PEOPLE_SCANS[job.id] = build_people_clusters(scan_faces, settings.match_threshold, job.id)
        scan_faces.clear()
        if job.cancelled:
            job.state = "cancelled"
            job.message = "Scan cancelled by user."
        elif not fatal:
            job.state = "partially_completed" if job.failed_images else "completed"
            job.message = None
        job.expires_at = utcnow() + timedelta(minutes=settings.match_gallery_retention_minutes)
        db.commit()

        if job.state in ("completed", "cancelled") and reference and not reference.deleted_at:
            try:
                delete_selfie(db, reference)
            except Exception:  # pragma: no cover
                logger.warning("selfie_cleanup_failed", extra={"job_id": job_id})

        logger.info(
            "scan_finished",
            extra={
                "job_id": job_id,
                "state": job.state,
                "total_images": job.total_images,
                "matches": job.matching_photos,
                "failed": job.failed_images,
            },
        )
        return {"job_id": job_id, "state": job.state}
    except Exception as exc:  # noqa: BLE001
        logger.error("scan_crashed", extra={"job_id": job_id, "error": type(exc).__name__})
        db.rollback()
        job = db.get(ScanJob, job_id)
        if job is not None:
            job.state = "failed"
            job.message = "The scan failed. You can retry from the dashboard."
            job.finished_at = utcnow()
            db.commit()
        return {"job_id": job_id, "state": "failed"}
    finally:
        db.close()


def _process_image(db, job, session, cipher, settings, provider, item: dict, embedding, scan_faces: list[dict]) -> None:
    image_id = str(item.get("id", ""))
    if not image_id or SAFE_ID.sub("_", image_id) != image_id:
        job.failed_images += 1
        return
    destination = settings.temp_path / f"match_{job.id}_{image_id}.img"
    try:
        download_ok = False
        for attempt in range(settings.retry_max_attempts + 1):
            try:
                drive_service.download_image(db, session, cipher, settings, image_id, destination, settings.max_image_bytes)
                download_ok = True
                break
            except RateLimitedError:
                time.sleep(min(2 ** (attempt + 1), 30))
            except Exception:
                break
        if not download_ok or not destination.exists():
            job.failed_images += 1
            return

        image = load_image(destination)
        local_faces: list[dict] = []
        result = compare_image_multi(
            provider, image, [embedding], settings.match_threshold, mode="any", face_records=local_faces
        )
        name = str(item.get("name", image_id))[:512]
        for face_index, face_record in enumerate(local_faces):
            face_record.update(
                image_id=image_id, name=name, file_path=str(destination), face_index=face_index
            )
        if local_faces:
            PEOPLE_FILES.setdefault(job.id, set()).add(str(destination))
        scan_faces.extend(local_faces)
        del image
        job.faces_detected += result["faces_detected"]
        if result["matched"]:
            db.add(
                MatchRecord(
                    id=f"{job.id}_{image_id}"[:64],
                    job_id=job.id,
                    session_id=job.session_id,
                    image_id=image_id,
                    name=name,
                    confidence=float(result["confidence"]),
                    modified_time=str(item.get("modifiedTime") or "")[:64] or None,
                    file_path=str(destination),
                )
            )
            job.matching_photos += 1
        elif not local_faces:
            destination.unlink(missing_ok=True)
        job.processed_images += 1
    except Exception:  # noqa: BLE001 - one bad image must not abort the album
        destination.unlink(missing_ok=True)
        job.failed_images += 1
        job.processed_images += 1
    finally:
        fields = progress_fields(job)
        job.remaining_images = fields["remaining_images"]
        job.percent = fields["percent"]
        db.commit()
