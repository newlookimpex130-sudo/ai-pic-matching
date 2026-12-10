import logging

from app.core.config import Settings
from app.modules.recognition.mock_provider import MockProvider
from app.modules.recognition.opencv_provider import OpenCVProvider
from app.modules.recognition.provider import FaceProvider
from app.modules.recognition.sface_provider import SFaceProvider

logger = logging.getLogger(__name__)


def _dlib_provider(settings: Settings) -> FaceProvider:
    # Optional dependency: importing at module level would break installs without dlib.
    from app.modules.recognition.dlib_provider import DlibProvider

    return DlibProvider(settings)


def build_provider(settings: Settings) -> FaceProvider:
    choice = settings.face_provider.lower()
    if choice == "mock":
        return MockProvider()
    if choice == "opencv":
        return OpenCVProvider()
    if choice == "sface":
        return SFaceProvider(settings)
    if choice == "dlib":
        return _dlib_provider(settings)
    # auto: prefer the commercially usable model when weights are configured
    if settings.dlib_model_path and settings.dlib_landmarks_path:
        try:
            return _dlib_provider(settings)
        except Exception as exc:  # pragma: no cover - depends on local weights
            logger.warning("dlib_provider_unavailable", extra={"reason": str(exc)})
    logger.warning(
        "dev_provider_in_use",
        extra={
            "provider": "opencv-haar-dev",
            "reason": "no dlib weights configured; not for production identity decisions",
        },
    )
    return OpenCVProvider()
