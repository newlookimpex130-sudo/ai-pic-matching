from abc import ABC, abstractmethod
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class FaceBox:
    x: int
    y: int
    w: int
    h: int
    detection_score: float = 1.0
    landmarks: tuple[float, ...] = ()


@dataclass(frozen=True)
class ProviderInfo:
    name: str
    version: str
    production_ready: bool
    license_note: str


class FaceProvider(ABC):
    """Swap this implementation without changing the scanning pipeline."""

    info: ProviderInfo

    @abstractmethod
    def detect(self, image_bgr: np.ndarray) -> list[FaceBox]:
        ...

    @abstractmethod
    def embed(self, image_bgr: np.ndarray, face: FaceBox) -> np.ndarray:
        """Return a normalised embedding vector for one detected face."""

    def similarity(self, left: np.ndarray, right: np.ndarray) -> float:
        if left.size == 0 or right.size == 0:
            return 0.0
        a = left / (np.linalg.norm(left) or 1.0)
        b = right / (np.linalg.norm(right) or 1.0)
        return float(np.clip(np.dot(a, b), -1.0, 1.0))

    def crop(self, image_bgr: np.ndarray, face: FaceBox) -> np.ndarray:
        h, w = image_bgr.shape[:2]
        x1, y1 = max(0, face.x), max(0, face.y)
        x2, y2 = min(w, face.x + face.w), min(h, face.y + face.h)
        if x2 <= x1 or y2 <= y1:
            return image_bgr
        return image_bgr[y1:y2, x1:x2]
