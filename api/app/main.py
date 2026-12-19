# Entry point of the API. Uvicorn loads the `app` object from this file:
#   python -m uvicorn app.main:app --reload   (run from the api folder)

from fastapi import FastAPI

from app.routers import auth, health, me

# title/version show on the auto-generated docs page at /docs.
app = FastAPI(title="Golf Tracker API", version="0.1.0")

# Every router is mounted under /v1 (API versioning). Store builds stay
# installed for months, so breaking changes go in a future /v2 instead
# of changing /v1 under old app versions.
app.include_router(health.router, prefix="/v1")
# Sign-up and login: /v1/auth/register, /v1/auth/login (Step 4).
app.include_router(auth.router, prefix="/v1")
# The logged-in user's account: GET /v1/me (Step 4).
app.include_router(me.router, prefix="/v1")