"""Production provider using dlib's ResNet face recognition model.

Licensing: dlib source code and its shipped face recognition model are under
the Boost Software License, which permits commercial use. Verify the model
weight licence independently before production use — see docs/MODEL_LICENSING.md.
Model weights are NOT bundled; supply them through configuration.
"""

from pathlib import Path

import cv2
import dlib
import numpy as np

from app.core.config import Settings
from app.modules.recognition.provider import FaceBox, FaceProvider, ProviderInfo


class DlibProvider(FaceProvider):
    info = ProviderInfo(
        name="dlib-resnet-128d",
        version="dlib-19.24-resnet-v1",
        production_ready=True,
        license_note="Boost Software License (code + shipped model); verify weights independently.",
    )

    def __init__(self, settings: Settings):
        if not settings.dlib_model_path or not settings.dlib_landmarks_path:
            raise RuntimeError("DLIB_MODEL_PATH and DLIB_LANDMARKS_PATH must be configured.")
        model_path = Path(settings.dlib_model_path)
        landmarks_path = Path(settings.dlib_landmarks_path)
        if not model_path.is_file() or not landmarks_path.is_file():
            raise FileNotFoundError("dlib model or landmark weights were not found.")
        self._detector = dlib.get_frontal_face_detector()
        self._shape = dlib.shape_predictor(str(landmarks_path))
        self._recogniser = dlib.face_recognition_model_v1(str(model_path))

    def detect(self, image_bgr: np.ndarray) -> list[FaceBox]:
        if image_bgr is None or image_bgr.size == 0:
            return []
        rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
        rects = self._detector(rgb, 1)
        return [
            FaceBox(
                x=max(0, rect.left()), y=max(0, rect.top()),
                w=max(0, rect.right() - rect.left()), h=max(0, rect.bottom() - rect.top()),
                detection_score=1.0,
            )
            for rect in rects
        ]

    def embed(self, image_bgr: np.ndarray, face: FaceBox) -> np.ndarray:
        rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
        rect = dlib.rectangle(face.x, face.y, face.x + face.w, face.y + face.h)
        shape = self._shape(rgb, rect)
        descriptor = self._recogniser.compute_face_descriptor(rgb, shape)
        vector = np.asarray(descriptor, dtype=np.float32)
        return vector / (np.linalg.norm(vector) or 1.0)
