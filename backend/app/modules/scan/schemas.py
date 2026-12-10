from pydantic import BaseModel, Field

from app.modules.drive.schemas import ImageOut
from app.modules.drive.schemas import PageOut


class ScanIn(BaseModel):
    folder_id: str = Field(min_length=1, max_length=256)
    selfie_id: str = Field(min_length=1, max_length=128)


class ScanStartOut(BaseModel):
    job_id: str
    mode: str = "celery"


class ProgressOut(BaseModel):
    job_id: str
    state: str
    total_images: int
    processed_images: int
    remaining_images: int
    faces_detected: int
    matching_photos: int
    failed_images: int
    percent: float
    message: str | None = None
    started_at: str | None = None
    finished_at: str | None = None
