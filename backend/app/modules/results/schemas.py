from pydantic import BaseModel


class MatchOut(BaseModel):
    id: str
    image_id: str
    name: str
    confidence: float
    modified_time: str | None = None
    review_status: str
    image_url: str


class ReviewIn(BaseModel):
    status: str
