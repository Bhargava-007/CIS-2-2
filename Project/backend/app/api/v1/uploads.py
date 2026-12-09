import uuid
from io import BytesIO
from typing import Annotated

from fastapi import APIRouter, Depends, File, UploadFile, status
from PIL import Image, UnidentifiedImageError
from pydantic import BaseModel

from app.api.deps import get_current_user
from app.core.errors import ValidationAppError
from app.models.user import User
from app.storage import get_storage
from app.storage.base import ObjectStorage

router = APIRouter(prefix="/uploads", tags=["uploads"])

ALLOWED_CONTENT_TYPES: dict[str, str] = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
}
MAX_IMAGE_BYTES = 5 * 1024 * 1024


class UploadResponse(BaseModel):
    key: str
    public_url: str


def _validate_image_bytes(data: bytes, content_type: str | None) -> str:
    if content_type not in ALLOWED_CONTENT_TYPES:
        raise ValidationAppError(
            code="UNSUPPORTED_MEDIA_TYPE",
            message="Only JPEG, PNG, and WebP images are supported",
        )
    if len(data) == 0:
        raise ValidationAppError(code="EMPTY_FILE", message="Uploaded file is empty")
    if len(data) > MAX_IMAGE_BYTES:
        raise ValidationAppError(
            code="FILE_TOO_LARGE",
            message="Image must be 5 MB or smaller",
        )
    try:
        with Image.open(BytesIO(data)) as img:
            img.verify()
    except (UnidentifiedImageError, OSError) as exc:
        raise ValidationAppError(
            code="INVALID_IMAGE",
            message="Uploaded file is not a valid image",
        ) from exc
    return ALLOWED_CONTENT_TYPES[content_type]


@router.post("", response_model=UploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_image(
    _: Annotated[User, Depends(get_current_user)],
    storage: Annotated[ObjectStorage, Depends(get_storage)],
    file: Annotated[UploadFile, File()],
) -> UploadResponse:
    data = await file.read()
    ext = _validate_image_bytes(data, file.content_type)
    key = f"auctions/{uuid.uuid4()}.{ext}"
    target = storage.create_upload(key=key, content_type=file.content_type or "image/jpeg")
    public_url = storage.save_bytes(target.key, data)
    return UploadResponse(key=target.key, public_url=public_url)
