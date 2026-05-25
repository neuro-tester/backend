from dataclasses import dataclass
from typing import BinaryIO


@dataclass(frozen=True, slots=True)
class UploadFileCommand:
    user_id: int
    filename: str
    content: BinaryIO
    content_type: str | None = None
    size: int | None = None


@dataclass(frozen=True, slots=True)
class StoredFile:
    id: int
    user_id: int
    filename: str
    file_key: str
    file_url: str
    giga_file_id: str
    created_at: int


@dataclass(frozen=True, slots=True)
class DownloadedFile:
    file: StoredFile
    content: bytes


@dataclass(frozen=True, slots=True)
class UserFiles:
    user_id: int
    files: list[StoredFile]
