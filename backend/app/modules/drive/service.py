import io
import logging
import re
import urllib.parse
from pathlib import Path

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaIoBaseDownload
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import NotFoundError, RateLimitedError, ValidationError
from app.core.security import TokenCipher
from app.db.models import SessionRecord
from app.modules.auth.service import get_credentials

logger = logging.getLogger(__name__)

FOLDER_MIME = "application/vnd.google-apps.folder"
IMAGE_MIMES = (
    "image/jpeg",
    "image/png",
    "image/webp",
    "image/heic",
    "image/heif",
    "image/heic-sequence",
    "image/heif-sequence",
)
_ID_PATTERN = re.compile(r"^[\w-]{10,}$")
_LINK_PATTERNS = [
    re.compile(r"/drive/(?:u/\d+/)?folders/([\w-]{10,})"),
    re.compile(r"/file/d/([\w-]{10,})"),
]


def parse_folder_link(link: str) -> str:
    """Extract a Drive ID from a user-provided link without fetching the URL."""
    value = link.strip()
    if _ID_PATTERN.fullmatch(value):
        return value
    parsed = urllib.parse.urlparse(value if "://" in value else f"https://{value}")
    if parsed.hostname and not parsed.hostname.endswith(("google.com", "drive.google.com")):
        raise ValidationError("Only Google Drive links are accepted.")
    for pattern in _LINK_PATTERNS:
        match = pattern.search(parsed.path)
        if match:
            return match.group(1)
    query_id = urllib.parse.parse_qs(parsed.query).get("id", [None])[0]
    if query_id and _ID_PATTERN.fullmatch(query_id):
        return query_id
    raise ValidationError("That link does not contain a Google Drive folder ID.")


def drive_service(db: Session, session: SessionRecord, cipher: TokenCipher, settings: Settings):
    credentials = get_credentials(db, session, cipher, settings)
    return build("drive", "v3", credentials=credentials, cache_discovery=False)


def _guard(error: HttpError) -> None:
    status = getattr(getattr(error, "resp", None), "status", None)
    if status in (403, 429):
        raise RateLimitedError("Google Drive is rate limiting this request. Try again shortly.") from error
    if status == 404:
        raise NotFoundError("The folder or file was not found or is not accessible.") from error
    raise ValidationError("Google Drive rejected the request.") from error


def validate_folder(db, session, cipher, settings, link: str) -> dict:
    folder_id = parse_folder_link(link)
    service = drive_service(db, session, cipher, settings)
    try:
        file = (
            service.files()
            .get(fileId=folder_id, fields="id,name,mimeType", supportsAllDrives=True)
            .execute()
        )
    except HttpError as exc:
        _guard(exc)
        raise
    if file.get("mimeType") != FOLDER_MIME:
        raise ValidationError("That ID is not a Google Drive folder.")
    return {"id": file["id"], "name": file.get("name", ""), "mimeType": file["mimeType"]}


def list_folders(db, session, cipher, settings, parent_id: str = "root", page_token: str | None = None, page_size: int = 100) -> dict:
    service = drive_service(db, session, cipher, settings)
    q = f"'{parent_id}' in parents and mimeType = '{FOLDER_MIME}' and trashed = false"
    try:
        response = (
            service.files()
            .list(
                q=q,
                pageToken=page_token,
                pageSize=page_size,
                fields="nextPageToken,files(id,name,mimeType,modifiedTime)",
                orderBy="name",
                includeItemsFromAllDrives=True,
                supportsAllDrives=True,
            )
            .execute()
        )
    except HttpError as exc:
        _guard(exc)
        raise
    return {"items": response.get("files", []), "next_page_token": response.get("nextPageToken")}


def list_images(db, session, cipher, settings, folder_id: str, page_token: str | None = None, page_size: int = 100) -> dict:
    service = drive_service(db, session, cipher, settings)
    mime_query = " or ".join(f"mimeType = '{m}'" for m in IMAGE_MIMES)
    q = f"'{folder_id}' in parents and ({mime_query}) and trashed = false"
    try:
        response = (
            service.files()
            .list(
                q=q,
                pageToken=page_token,
                pageSize=page_size,
                fields="nextPageToken,files(id,name,mimeType,size,modifiedTime)",
                orderBy="name",
                includeItemsFromAllDrives=True,
                supportsAllDrives=True,
            )
            .execute()
        )
    except HttpError as exc:
        _guard(exc)
        raise
    return {"items": response.get("files", []), "next_page_token": response.get("nextPageToken")}


def get_folder_name(db, session, cipher, settings, folder_id: str) -> str:
    service = drive_service(db, session, cipher, settings)
    try:
        file = service.files().get(fileId=folder_id, fields="id,name,mimeType", supportsAllDrives=True).execute()
    except HttpError as exc:
        _guard(exc)
        raise
    if file.get("mimeType") != FOLDER_MIME:
        raise ValidationError("The selected ID is not a folder.")
    return file.get("name", "")


def download_image(db, session, cipher, settings, file_id: str, destination: Path, max_bytes: int) -> int:
    """Stream one authorized image to a secure temporary file. Never bundles the album."""
    service = drive_service(db, session, cipher, settings)
    try:
        meta = service.files().get(fileId=file_id, fields="size,mimeType", supportsAllDrives=True).execute()
        size = int(meta.get("size") or 0)
        if size > max_bytes:
            raise ValidationError("Image exceeds the configured size limit.")
        request = service.files().get_media(fileId=file_id)
        with io.FileIO(destination, "wb") as fh:
            downloader = MediaIoBaseDownload(fh, request, chunksize=256 * 1024)
            done = False
            while not done:
                _, done = downloader.next_chunk()
        written = destination.stat().st_size
        if written > max_bytes:
            destination.unlink(missing_ok=True)
            raise ValidationError("Image exceeds the configured size limit.")
        return written
    except HttpError as exc:
        destination.unlink(missing_ok=True)
        _guard(exc)
        raise
