from typing import Annotated

from fastapi import Cookie, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.errors import AuthenticationError
from app.core.security import SESSION_COOKIE_NAME, decode_access_token
from app.models.user import User
from app.services.auth_service import get_user_by_id


def get_current_user(
    db: Annotated[Session, Depends(get_db)],
    session_token: Annotated[str | None, Cookie(alias=SESSION_COOKIE_NAME)] = None,
) -> User:
    if not session_token:
        raise AuthenticationError(code="UNAUTHORIZED", message="Authentication required")
    user_id = decode_access_token(session_token)
    user = get_user_by_id(db, user_id)
    if user is None:
        raise AuthenticationError(code="UNAUTHORIZED", message="User account not found")
    return user


def get_optional_user(
    db: Annotated[Session, Depends(get_db)],
    session_token: Annotated[str | None, Cookie(alias=SESSION_COOKIE_NAME)] = None,
) -> User | None:
    if not session_token:
        return None
    try:
        user_id = decode_access_token(session_token)
    except AuthenticationError:
        return None
    return get_user_by_id(db, user_id)
