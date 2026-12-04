import hashlib
import os
import uuid
from pathlib import Path
from typing import BinaryIO

from app.core.config import get_settings

ALLOWED_EVIDENCE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".wav", ".mp3", ".m4a", ".pdf"}
ALLOWED_EVIDENCE_MIME_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp",
    "audio/wav",
    "audio/x-wav",
    "audio/mpeg",
    "audio/mp3",
    "audio/mp4",
    "audio/m4a",
    "audio/x-m4a",
    "application/pdf",
}


class StorageService:
    """Abstraction over local or object storage for uploaded evidence and audio."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.base_path = Path(self.settings.local_storage_path).resolve()
        self.base_path.mkdir(parents=True, exist_ok=True)

    def save_bytes(
        self,
        data: bytes,
        subdir: str,
        extension: str,
    ) -> tuple[str, str, str]:
        """Save bytes to storage and return (file_key, file_url, sha256_checksum)."""
        ext = extension if extension.startswith(".") else f".{extension}"
        safe_subdir = subdir.strip("/\\")
        target_dir = self.base_path / safe_subdir
        target_dir.mkdir(parents=True, exist_ok=True)

        filename = f"{uuid.uuid4()}{ext.lower()}"
        file_path = target_dir / filename
        file_path.write_bytes(data)

        checksum = hashlib.sha256(data).hexdigest()
        file_key = f"{safe_subdir}/{filename}"
        file_url = f"/storage/{file_key}"
        return file_key, file_url, checksum

    def save_stream(self, stream: BinaryIO, subdir: str, extension: str) -> tuple[str, str, str]:
        """Read stream and persist via save_bytes."""
        data = stream.read()
        return self.save_bytes(data, subdir, extension)

    def resolve_local_path(self, file_key: str) -> Path:
        """Resolve a stored key safely within the storage root."""
        candidate = (self.base_path / file_key).resolve()
        if not str(candidate).startswith(str(self.base_path)):
            raise ValueError("Invalid storage key path traversal detected.")
        if not os.path.exists(candidate):
            raise FileNotFoundError(f"Stored file not found: {file_key}")
        return candidate
