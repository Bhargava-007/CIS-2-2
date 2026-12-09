from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class UploadTarget:
    """Presigned-URL-shaped upload descriptor."""

    key: str
    upload_url: str
    method: str
    public_url: str
    content_type: str


class ObjectStorage(Protocol):
    """Cloud-ready object storage abstraction."""

    def create_upload(self, key: str, content_type: str) -> UploadTarget: ...

    def public_url(self, key: str) -> str: ...

    def save_bytes(self, key: str, data: bytes) -> str: ...


class LocalDiskStorage:
    """Local filesystem storage implementation for development."""

    def __init__(self, base_dir: str | Path, public_prefix: str = "/uploads") -> None:
        self.base_dir = Path(base_dir).resolve()
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.public_prefix = public_prefix.rstrip("/")

    def _resolve_safe(self, key: str) -> Path:
        clean_key = key.lstrip("/").replace("\\", "/")
        target = (self.base_dir / clean_key).resolve()
        if self.base_dir not in target.parents and target != self.base_dir:
            raise ValueError("Invalid storage key path")
        return target

    def create_upload(self, key: str, content_type: str) -> UploadTarget:
        clean_key = key.lstrip("/")
        return UploadTarget(
            key=clean_key,
            upload_url=f"/api/v1/uploads/local/{clean_key}",
            method="PUT",
            public_url=self.public_url(clean_key),
            content_type=content_type,
        )

    def public_url(self, key: str) -> str:
        clean_key = key.lstrip("/")
        return f"{self.public_prefix}/{clean_key}"

    def save_bytes(self, key: str, data: bytes) -> str:
        target = self._resolve_safe(key)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return self.public_url(key)
