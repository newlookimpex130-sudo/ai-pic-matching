"""OpenCV YuNet detection + SFace recognition (Apache-2.0; official weights)."""

from pathlib import Path

import cv2
import numpy as np

from app.core.config import Settings
from app.modules.recognition.provider import FaceBox, FaceProvider, ProviderInfo


def _model_file(configured: str, bundled_name: str) -> Path:
    configured_path = Path(configured) if configured else None
    if configured_path and configured_path.is_file():
        return configured_path
    fallback = Path("/app/models") / bundled_name
    if fallback.is_file():
        return fallback
    raise FileNotFoundError("SFace detector or recognition weights were not found.")


class SFaceProvider(FaceProvider):
    info = ProviderInfo(
        name="opencv-sface-128d",
        version="yunet-2023mar+sface-2021dec",
        production_ready=True,
        license_note="OpenCV Zoo Apache-2.0; official YuNet/SFace ONNX weights.",
    )

    def __init__(self, settings: Settings):
        detector_path = _model_file(settings.sface_detector_path, "face_detection_yunet_2023mar.onnx")
        model_path = _model_file(settings.sface_model_path, "face_recognition_sface_2021dec.onnx")
        self._detector = cv2.FaceDetectorYN_create(str(detector_path), "", (320, 320))
        self._recognizer = cv2.FaceRecognizerSF_create(str(model_path), "")

    def detect(self, image_bgr: np.ndarray) -> list[FaceBox]:
        if image_bgr is None or image_bgr.size == 0:
            return []
        height, width = image_bgr.shape[:2]
        self._detector.setInputSize((width, height))
        _, faces = self._detector.detect(image_bgr)
        if faces is None:
            return []
        result = []
        for raw in faces:
            x, y, w, h = (int(round(float(v))) for v in raw[:4])
            result.append(
                FaceBox(
                    x=x, y=y, w=w, h=h,
                    detection_score=float(raw[14]),
                    landmarks=tuple(float(v) for v in raw[4:14]),
                )
            )
        return result

    def embed(self, image_bgr: np.ndarray, face: FaceBox) -> np.ndarray:
        if len(face.landmarks) == 10:
            raw = np.array(
                [[face.x, face.y, face.w, face.h, *face.landmarks, face.detection_score]],
                dtype=np.float32,
            )
            aligned = self._recognizer.alignCrop(image_bgr, raw)
        else:
            crop = self.crop(image_bgr, face)
            aligned = cv2.resize(crop, (112, 112), interpolation=cv2.INTER_LINEAR)
        vector = np.asarray(self._recognizer.feature(aligned), dtype=np.float32).flatten()
        return vector / (np.linalg.norm(vector) or 1.0)
