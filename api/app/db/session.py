from collections.abc import Generator

# Database connection setup: one engine for the app, one session per request.

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

# The engine owns a pool of open connections to Postgres; create it once.
# pool_pre_ping tests a pooled connection before using it, so connections
# the server dropped while idle (common on Railway) are replaced quietly.
engine = create_engine(settings.database_url, pool_pre_ping=True)

# Factory for sessions: SessionLocal() gives a new session (one unit of work).
# autoflush=False: changes are only sent to the DB when we flush/commit,
#   which makes behaviour easier to predict.
# expire_on_commit=False: objects stay readable after commit (handy when
#   returning a just-saved object from an endpoint).
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency: one session per request, always closed after.

    Code before `yield` runs before the endpoint; the `finally` block runs
    after the response, even if the endpoint raised an error.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()