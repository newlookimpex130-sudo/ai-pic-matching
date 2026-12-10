from pydantic import BaseModel


class SelfieOut(BaseModel):
    selfie_id: str
    face_detected: bool
    width: int
    height: int
    quality: dict
    preview_url: str
