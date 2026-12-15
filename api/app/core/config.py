# App settings, loaded from environment variables.
# Locally they come from api/.env (gitignored). On Railway there is no
# .env file: the same names are set as real environment variables.
# api/.env.example lists every variable the app needs (no real values).

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    # env_file is relative to the folder you run from, so always start
    # the server (and Alembic) from the api folder.
    # extra="ignore": unknown variables in .env don't cause errors.
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Each field reads the env var with the same name, case-insensitive:
    # database_url <- DATABASE_URL. A field with no default is required,
    # so the app refuses to start if it's missing (fail fast).
    # Format: postgresql+psycopg://USER:PASSWORD@HOST:PORT/DBNAME
    # (+psycopg tells SQLAlchemy to use the psycopg 3 driver).
    database_url: str

    # --- Auth (Step 4: AUTH-6, SEC-2, SEC-7) ---

    # Key that signs access tokens (HS256). Anyone holding it can mint valid
    # tokens, so it lives only in .env / server env vars, never in the repo.
    # min_length makes the app refuse to start with a short, weak secret.
    jwt_secret: str = Field(min_length=32)

    # Access tokens can't be revoked once issued, so they're short-lived:
    # a leaked one stops working on its own after this many minutes.
    access_token_minutes: int = 15

    # Refresh tokens keep the user logged in. They're rotated on every use
    # and only their SHA-256 hash is stored, so they can be revoked.
    refresh_token_days: int = 30


# One shared instance; import it as `from app.core.config import settings`.
settings = Settings()