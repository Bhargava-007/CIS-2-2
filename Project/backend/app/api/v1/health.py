from fastapi import APIRouter, status
from fastapi.responses import JSONResponse

from app.core.db import check_db_ready
from app.core.errors import error_envelope
from app.schemas.health import HealthResponse, ReadyResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Liveness probe."""
    return HealthResponse(status="ok")


@router.get("/ready", response_model=ReadyResponse)
def ready() -> ReadyResponse | JSONResponse:
    """Readiness probe verifying database connectivity."""
    if not check_db_ready():
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=error_envelope("DB_UNAVAILABLE", "Database is not ready"),
        )
    return ReadyResponse(status="ok", database="ok")
