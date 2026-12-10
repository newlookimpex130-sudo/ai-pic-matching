import numpy as np
import pytest

from app.core.errors import ValidationError
from app.modules.recognition.mock_provider import MockProvider
from app.modules.recognition.service import (
    bytes_to_embedding,
    compare_image,
    embedding_to_bytes,
    image_quality,
    load_image,
)
from tests.conftest import image_bytes
from pathlib import Path


def test_similarity_identical_and_orthogonal():
    provider = MockProvider()
    a = np.array([1.0, 0.0], dtype=np.float32)
    b = np.array([0.0, 1.0], dtype=np.float32)
    assert provider.similarity(a, a) == pytest.approx(1.0)
    assert provider.similarity(a, b) == pytest.approx(0.0)


def test_match_and_false_positive(tmp_path):
    provider = MockProvider(vector=np.array([1.0, 0.0], dtype=np.float32))
    path = tmp_path / "photo.png"
    path.write_bytes(image_bytes("PNG"))
    image = load_image(path)
    matched = compare_image(provider, image, np.array([1.0, 0.0], dtype=np.float32), 0.6)
    assert matched["matched"] is True
    assert matched["confidence"] == pytest.approx(1.0)
    false_positive = compare_image(provider, image, np.array([0.0, 1.0], dtype=np.float32), 0.6)
    assert false_positive["matched"] is False


def test_no_face_means_no_match():
    provider = MockProvider(face_count=0)
    image = np.zeros((100, 100, 3), dtype=np.uint8)
    result = compare_image(provider, image, np.array([1.0, 0.0], dtype=np.float32), 0.6)
    assert result == {"matched": False, "confidence": 0.0, "faces_detected": 0}


def test_embedding_serialization():
    vector = np.array([0.5, 0.5], dtype=np.float32)
    assert np.allclose(bytes_to_embedding(embedding_to_bytes(vector)), vector)


def test_load_image_formats_and_orientation(tmp_path):
    for fmt in ("PNG", "JPEG", "WEBP"):
        path = tmp_path / f"photo.{fmt.lower()}"
        path.write_bytes(image_bytes(fmt))
        image = load_image(path)
        assert image.shape[:2] == (200, 200)


def test_invalid_image_rejected(tmp_path):
    path = tmp_path / "broken.png"
    path.write_bytes(b"not an image")
    with pytest.raises(ValidationError):
        load_image(path)


def test_quality_checks():
    flat = np.full((100, 100, 3), 128, dtype=np.uint8)
    flat_result = image_quality(flat)
    assert flat_result["passed"] is False
    assert "image is blurry" in flat_result["issues"]

    rng = np.random.default_rng(0)
    textured = rng.integers(0, 255, (100, 100, 3), dtype=np.uint8)
    result = image_quality(textured)
    assert result["passed"] is True
    assert "sharpness" in result
