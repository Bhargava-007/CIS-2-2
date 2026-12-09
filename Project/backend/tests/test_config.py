import pytest

from app.core.config import DEFAULT_JWT_SECRET, Settings


def test_production_rejects_default_or_short_jwt_secret() -> None:
    with pytest.raises(ValueError, match="JWT_SECRET_KEY"):
        Settings(
            app_env="production",
            jwt_secret_key=DEFAULT_JWT_SECRET,
            cookie_secure=True,
        )

    with pytest.raises(ValueError, match="JWT_SECRET_KEY"):
        Settings(
            app_env="staging",
            jwt_secret_key="too-short",
            cookie_secure=True,
        )


def test_production_rejects_insecure_cookie() -> None:
    with pytest.raises(ValueError, match="COOKIE_SECURE"):
        Settings(
            app_env="production",
            jwt_secret_key="a" * 32,
            cookie_secure=False,
        )


def test_production_accepts_valid_config() -> None:
    s = Settings(
        app_env="production",
        jwt_secret_key="x" * 32,
        cookie_secure=True,
    )
    assert s.app_env == "production"
    assert s.cookie_secure is True
