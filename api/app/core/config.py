# App settings, loaded from environment variables.
# Locally they come from api/.env (gitignored). On Railway there is no
# .env file: the same names are set as real environment variables.
# api/.env.example lists every variable the app needs (no real values).

from pydantic_settings import BaseSettings, SettingsConfigDict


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


# One shared instance; import it as `from app.core.config import settings`.
settings = Settings()