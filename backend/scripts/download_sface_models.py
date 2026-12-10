"""Download checksum-verified official OpenCV Zoo SFace/YuNet weights."""

import hashlib
import urllib.request
from pathlib import Path

BASE = "https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/"
DEST = Path("/app/models")
MODELS = [
    (
        "face_detection_yunet_2023mar.onnx",
        "face_detection_yunet/face_detection_yunet_2023mar.onnx",
        "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4",
    ),
    (
        "face_recognition_sface_2021dec.onnx",
        "face_recognition_sface/face_recognition_sface_2021dec.onnx",
        "0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79",
    ),
]


def valid(path: Path, checksum: str) -> bool:
    return path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == checksum


def main() -> None:
    DEST.mkdir(parents=True, exist_ok=True)
    for name, relative, checksum in MODELS:
        output = DEST / name
        if valid(output, checksum):
            continue
        temporary = output.with_suffix(".download")
        urllib.request.urlretrieve(BASE + relative, temporary)
        if not valid(temporary, checksum):
            temporary.unlink(missing_ok=True)
            raise RuntimeError(f"checksum verification failed for {name}")
        temporary.replace(output)
        print(f"downloaded {name}")


if __name__ == "__main__":
    main()
