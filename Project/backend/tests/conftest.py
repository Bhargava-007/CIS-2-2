from collections.abc import Generator

import pytest
from app.core.db import get_engine
from app.core.rate_limit import auth_rate_limiter
from app.main import create_app
from fastapi.testclient import TestClient
from sqlalchemy import text


@pytest.fixture(autouse=True)
def reset_state() -> Generator[None, None, None]:
    auth_rate_limiter.reset()
    with get_engine().begin() as conn:
        conn.execute(text("TRUNCATE TABLE bids, auctions, users RESTART IDENTITY CASCADE"))
    yield
    auth_rate_limiter.reset()


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app())
