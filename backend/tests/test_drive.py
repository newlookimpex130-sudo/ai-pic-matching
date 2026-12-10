import pytest

from app.core.errors import ValidationError
from app.modules.drive import service
from app.modules.drive.service import parse_folder_link


class _Files:
    def __init__(self, pages, calls):
        self.pages = pages
        self.calls = calls
        self.index = 0

    def get(self, **kwargs):
        self.calls.append(("get", kwargs))
        return self

    def list(self, **kwargs):
        self.calls.append(("list", kwargs))
        return self

    def execute(self):
        page = self.pages[self.index]
        self.index += 1
        return page


class _Service:
    def __init__(self, pages):
        self.calls = []
        self._files = _Files(pages, self.calls)

    def files(self):
        return self._files


def test_parse_folder_link():
    assert parse_folder_link("https://drive.google.com/drive/folders/abcDEF123456") == "abcDEF123456"
    assert parse_folder_link("https://drive.google.com/drive/u/1/folders/abcDEF123456") == "abcDEF123456"
    assert parse_folder_link("https://drive.google.com/open?id=abcDEF123456") == "abcDEF123456"
    assert parse_folder_link("abcDEF123456") == "abcDEF123456"
    with pytest.raises(ValidationError):
        parse_folder_link("https://evil.example.com/folders/abcDEF123456")
    with pytest.raises(ValidationError):
        parse_folder_link("not a link")


def test_list_folders_pagination(monkeypatch):
    fake = _Service(
        [
            {"files": [{"id": "a", "name": "Album A", "mimeType": service.FOLDER_MIME}], "nextPageToken": "next"},
            {"files": [{"id": "b", "name": "Album B", "mimeType": service.FOLDER_MIME}]},
        ]
    )
    monkeypatch.setattr(service, "drive_service", lambda *a, **k: fake)
    first = service.list_folders(None, None, None, None)
    second = service.list_folders(None, None, None, None, "next")
    assert first["items"][0]["name"] == "Album A"
    assert first["next_page_token"] == "next"
    assert second["items"][0]["name"] == "Album B"
    assert second["next_page_token"] is None
    assert fake.calls[0][1]["q"].startswith("'root' in parents")


def test_list_images_minimal_formats(monkeypatch):
    fake = _Service([{"files": []}])
    monkeypatch.setattr(service, "drive_service", lambda *a, **k: fake)
    service.list_images(None, None, None, None, "folder-id")
    query = fake.calls[0][1]["q"]
    for mime in ("image/jpeg", "image/png", "image/webp", "image/heic", "image/heif"):
        assert mime in query
    assert "trashed = false" in query


def test_validate_folder_rejects_file(monkeypatch):
    fake = _Service([{"id": "x", "name": "photo.jpg", "mimeType": "image/jpeg"}])
    monkeypatch.setattr(service, "drive_service", lambda *a, **k: fake)
    with pytest.raises(ValidationError):
        service.validate_folder(None, None, None, None, "https://drive.google.com/drive/folders/x")


def test_folder_endpoint_requires_connection(client):
    response = client.post(
        "/api/v1/drive/folders/validate", json={"link": "https://drive.google.com/drive/folders/x"}
    )
    assert response.status_code == 409
