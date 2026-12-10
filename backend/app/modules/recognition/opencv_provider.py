"""Development / CI provider. NOT a biometric recognition model.

Uses OpenCV's bundled Haar cascade for detection and a normalised image
descriptor for embedding. It exists so the full pipeline can be exercised
without model weights. It must not be used to make real identity decisions.
"""

import cv2
import numpy as np

from app.modules.recognition.provider import FaceBox, FaceProvider, ProviderInfo


class OpenCVProvider(FaceProvider):
    info = ProviderInfo(
        name="opencv-haar-dev",
        version="haar-1.0",
        production_ready=False,
        license_note="OpenCV Apache-2.0 code; descriptor is not a recognition model. Development only.",
    )

    def __init__(self) -> None:
        self._cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        )

    def detect(self, image_bgr: np.ndarray) -> list[FaceBox]:
        if image_bgr is None or image_bgr.size == 0:
            return []
        gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
        scale = 800.0 / max(gray.shape)
        if scale < 1.0:
            gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        faces = self._cascade.detectMultiScale(
            gray, scaleFactor=1.1, minNeighbors=5, minSize=(40, 40)
        )
        divisor = scale or 1.0
        return [
            FaceBox(
                x=int(x / divisor), y=int(y / divisor),
                w=int(w / divisor), h=int(h / divisor), detection_score=1.0,
            )
            for (x, y, w, h) in faces
        ]

    def embed(self, image_bgr: np.ndarray, face: FaceBox) -> np.ndarray:
        crop = self.crop(image_bgr, face)
        gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
        small = cv2.resize(gray, (32, 32), interpolation=cv2.INTER_AREA).astype(np.float32)
        vector = small.flatten()
        return vector / (np.linalg.norm(vector) or 1.0)
