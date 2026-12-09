from functools import lru_cache
from pathlib import Path

from app.core.config import get_settings
from app.storage.base import LocalDiskStorage, ObjectStorage

_BACKEND_ROOT = Path(__file__).resolve().parents[2]


@lru_cache
def get_storage() -> ObjectStorage:
    settings = get_settings()
    storage_dir = Path(settings.local_storage_dir)
    if not storage_dir.is_absolute():
        storage_dir = _BACKEND_ROOT / storage_dir
    return LocalDiskStorage(base_dir=storage_dir, public_prefix="/uploads")
