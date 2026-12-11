from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.errors import ValidationError
from app.modules.recognition.multi_matching import compare_image_multi
from app.modules.recognition.provider import FaceBox, FaceProvider


def load_image(path: Path, max_pixels: int = 4_000_000) -> np.ndarray:
    try:
        with Image.open(path) as img:
            img = ImageOps.exif_transpose(img)  # normalise orientation
            if img.width * img.height > max_pixels:
                scale = (max_pixels / (img.width * img.height)) ** 0.5
                img = img.resize(
                    (max(1, int(img.width * scale)), max(1, int(img.height * scale))),
                    Image.Resampling.LANCZOS,
                )
            img = img.convert("RGB")
            rgb = np.asarray(img).copy()
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        if getattr(exc, "args", None) and "decoder plugin" in str(exc).lower():
            raise ValidationError("HEIC/HEIF decoding is not available on this server.") from exc
        raise ValidationError("The file could not be decoded as an image.") from exc
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)


def image_quality(image_bgr: np.ndarray) -> dict:
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    sharpness = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    brightness = float(gray.mean())
    issues: list[str] = []
    if sharpness < 35:
        issues.append("image is blurry")
    if brightness < 35:
        issues.append("image is too dark")
    elif brightness > 225:
        issues.append("image is overexposed")
    return {"passed": not issues, "issues": issues, "sharpness": round(sharpness, 2), "brightness": round(brightness, 2)}


def best_face(provider: FaceProvider, image_bgr: np.ndarray) -> tuple[FaceBox, np.ndarray] | None:
    faces = provider.detect(image_bgr)
    if not faces:
        return None
    ranked = sorted(faces, key=lambda f: f.w * f.h, reverse=True)
    face = ranked[0]
    return face, provider.embed(image_bgr, face)


def compare_image(
    provider: FaceProvider,
    image_bgr: np.ndarray,
    reference_embedding: np.ndarray,
    threshold: float,
) -> dict:
    result = compare_image_multi(
        provider,
        image_bgr,
        [reference_embedding],
        threshold,
        mode="any",
    )
    return {
        "matched": result["matched"],
        "confidence": result["confidence"],
        "faces_detected": result["faces_detected"],
    }


def embedding_to_bytes(embedding: np.ndarray) -> bytes:
    return np.asarray(embedding, dtype=np.float32).tobytes()


def bytes_to_embedding(value: bytes | None) -> np.ndarray:
    if not value:
        return np.array([], dtype=np.float32)
    return np.frombuffer(value, dtype=np.float32)
