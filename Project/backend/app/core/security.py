import uuid
from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from app.core.config import get_settings
from app.core.errors import AuthenticationError

_hasher = PasswordHasher()
SESSION_COOKIE_NAME = "gavel_session"


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except VerifyMismatchError:
        return False


def create_access_token(user_id: uuid.UUID) -> str:
    settings = get_settings()
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.jwt_expire_minutes)).timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> uuid.UUID:
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
        sub = payload.get("sub")
        if not isinstance(sub, str):
            raise AuthenticationError(code="INVALID_TOKEN", message="Invalid authentication token")
        return uuid.UUID(sub)
    except jwt.ExpiredSignatureError as exc:
        raise AuthenticationError(
            code="TOKEN_EXPIRED", message="Authentication token has expired"
        ) from exc
    except (jwt.InvalidTokenError, ValueError) as exc:
        raise AuthenticationError(
            code="INVALID_TOKEN", message="Invalid authentication token"
        ) from exc
