"""Deterministic provider for automated tests. Produces no real biometrics."""

import numpy as np

from app.modules.recognition.provider import FaceBox, FaceProvider, ProviderInfo


class MockProvider(FaceProvider):
    info = ProviderInfo(
        name="mock", version="test-1.0", production_ready=False,
        license_note="Test double. Not a recognition model.",
    )

    def __init__(self, face_count: int = 1, vector: np.ndarray | None = None):
        self.face_count = face_count
        self.vector = vector if vector is not None else np.array([1.0, 0.0], dtype=np.float32)

    def detect(self, image_bgr: np.ndarray) -> list[FaceBox]:
        if self.face_count == 0:
            return []
        h, w = image_bgr.shape[:2] if image_bgr is not None and image_bgr.size else (100, 100)
        side = min(h, w) // 2
        return [FaceBox(x=w // 4, y=h // 4, w=side, h=side)]

    def embed(self, image_bgr: np.ndarray, face: FaceBox) -> np.ndarray:
        return self.vector / (np.linalg.norm(self.vector) or 1.0)
