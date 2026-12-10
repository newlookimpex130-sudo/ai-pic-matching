from pydantic import BaseModel, Field


class FolderLinkIn(BaseModel):
    link: str = Field(min_length=1, max_length=2048)


class FolderOut(BaseModel):
    id: str
    name: str
    mimeType: str
    fileCount: int | None = None
    modifiedTime: str | None = None


class ImageOut(BaseModel):
    id: str
    name: str
    mimeType: str
    size: int | None = None
    modifiedTime: str | None = None


class PageOut(BaseModel):
    items: list
    next_page_token: str | None = None
    total: int | None = None
