# Health check: GET /v1/health
# Confirms the API is running AND can reach Postgres.
# Railway's health checks (and you, when debugging) call this.

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.session import get_db

# A router is a group of related routes. main.py mounts it with the /v1
# prefix, so "/health" here becomes "/v1/health".
# `tags` only groups the endpoints on the /docs page.
router = APIRouter(tags=["health"])


@router.get("/health")
def health(
    # Dependency injection: FastAPI calls get_db() and passes the session
    # in as `db`. It is closed automatically after the request.
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, str]:
    try:
        # Cheapest possible query: only proves the connection works.
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        # 503 Service Unavailable = "I'm up, but something I depend on
        # (the database) is down". `from exc` keeps the original error
        # in the server log for debugging.
        raise HTTPException(status_code=503, detail="database unavailable") from exc
    return {"status": "ok", "database": "ok"}