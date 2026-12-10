import io
import json
import logging
import os
from datetime import timedelta
from pathlib import Path

from PIL import Image
from sqlalchemy.orm import Session

from app.core.errors import ValidationError
from app.core.security import new_token
from app.db.models import ReferenceImage, SessionRecord, utcnow
from app.modules.recognition.provider import FaceProvider
from app.modules.recognition.service import (
    best_face,
    embedding_to_bytes,
    image_quality,
    load_image,
)

logger = logging.getLogger(__name__)

ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP", "HEIF", "HEIC"}
EXTENSIONS = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp", "HEIF": ".heic", "HEIC": ".heic"}


def save_selfie(
    db: Session,
    session: SessionRecord,
    settings,
    provider: FaceProvider,
    filename: str,
    content: bytes,
) -> ReferenceImage:
    if not content:
        raise ValidationError("The uploaded file is empty.")
    if len(content) > settings.max_upload_bytes:
        raise ValidationError("The uploaded image exceeds the size limit.")

    try:
        with Image.open(io.BytesIO(content)) as probe:
            image_format = (probe.format or "").upper()
            probe.verify()
    except Exception as exc:
        raise ValidationError(
            "Unsupported or corrupt image. Use JPG, JPEG, PNG, WebP, HEIC or HEIF."
        ) from exc
    if image_format not in ALLOWED_FORMATS:
        raise ValidationError(f"{image_format or 'This'} format is not supported.")

    selfie_id = new_token()
    extension = EXTENSIONS.get(image_format, ".img")
    path = settings.temp_path / f"selfie_{selfie_id}{extension}"
    with open(path, "wb") as fh:
        fh.write(content)
    try:
        os.chmod(path, 0o600)
    except OSError:  # pragma: no cover - Windows ignores POSIX mode
        pass

    try:
        image = load_image(path)
        quality = image_quality(image)
        best = best_face(provider, image)
        embedding = embedding_to_bytes(best[1]) if best else None
        record = ReferenceImage(
            id=selfie_id,
            session_id=session.id,
            file_path=str(path),
            original_name=Path(filename).name[:255],
            mime_type=Image.MIME.get(image_format, "image/jpeg"),
            width=int(image.shape[1]),
            height=int(image.shape[0]),
            face_detected=bool(best),
            quality_json=json.dumps(quality),
            embedding=embedding,
            embedding_dim=len(best[1]) if best else None,
            model_version=provider.info.version,
            expires_at=utcnow() + timedelta(minutes=settings.reference_retention_minutes),
        )
        db.add(record)
        db.commit()
        logger.info("selfie_stored", extra={"session_id": session.id, "face_detected": bool(best)})
        return record
    except Exception:
        path.unlink(missing_ok=True)
        raise


def delete_selfie(db: Session, record: ReferenceImage) -> None:
    path = Path(record.file_path)
    path.unlink(missing_ok=True)
    record.embedding = None
    record.deleted_at = utcnow()
    db.commit()
    logger.info("selfie_deleted", extra={"session_id": record.session_id})
