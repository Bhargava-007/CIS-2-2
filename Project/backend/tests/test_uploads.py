from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image


def _make_png_bytes() -> bytes:
    buf = BytesIO()
    img = Image.new("RGB", (32, 32), color=(246, 244, 239))
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_upload_valid_and_invalid_images(client: TestClient) -> None:
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "uploader@example.com",
            "display_name": "Kiran Desai",
            "password": "strong-password-123",
        },
    )

    png_bytes = _make_png_bytes()
    ok = client.post(
        "/api/v1/uploads",
        files={"file": ("item.png", png_bytes, "image/png")},
    )
    assert ok.status_code == 201
    data = ok.json()
    assert data["key"].startswith("auctions/")
    assert data["public_url"].startswith("/uploads/auctions/")

    fetched = client.get(data["public_url"])
    assert fetched.status_code == 200
    assert fetched.content == png_bytes

    bad_type = client.post(
        "/api/v1/uploads",
        files={"file": ("script.txt", b"hello", "text/plain")},
    )
    assert bad_type.status_code == 422
    assert bad_type.json()["error"]["code"] == "UNSUPPORTED_MEDIA_TYPE"

    corrupt = client.post(
        "/api/v1/uploads",
        files={"file": ("fake.png", b"not-a-png", "image/png")},
    )
    assert corrupt.status_code == 422
    assert corrupt.json()["error"]["code"] == "INVALID_IMAGE"
