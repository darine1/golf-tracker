"""
Request and response bodies for the auth endpoints (AUTH-1, AUTH-2,
AUTH-6, SET-1, SEC-5).

FastAPI validates every request against these before a route runs, and
answers anything invalid with a 422, so route code can trust its input.
"""
import uuid
from datetime import datetime
from typing import Annotated

from pydantic import (
    AfterValidator,
    BaseModel,
    EmailStr,
    Field,
    StringConstraints,
    field_validator,
)

from app.core.passwords import is_common_password

# --- Reusable field types ---

# A valid email address, lowercased. The users table has a CHECK that
# emails are lowercase, so normalizing here means "Darin@X.com" and
# "darin@x.com" are the same account at sign-up and at login.
Email = Annotated[EmailStr, AfterValidator(str.lower)]

# 128 max because Argon2 hashes the whole input: a 10 MB "password" would
# tie the server up on purpose. No real password is that long.
NewPassword = Annotated[str, Field(min_length=8, max_length=128)]

# Login doesn't enforce the 8-character minimum: if the rules ever change,
# older accounts must still be able to log in. The cap still applies.
LoginPassword = Annotated[str, Field(min_length=1, max_length=128)]

# Trimmed so "  Darin " is stored as "Darin". 50 matches users.display_name.
DisplayName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)
]


# --- Requests ---

class RegisterRequest(BaseModel):
    """POST /v1/auth/register (AUTH-1)."""
    email: Email
    display_name: DisplayName
    password: NewPassword

    @field_validator("password")
    @classmethod
    def reject_common_password(cls, value: str) -> str:
        # Runs after the length check above, so value is already 8-128 chars.
        # The error tells the user exactly what to fix, and is safe to show
        # because it says nothing about other accounts.
        if is_common_password(value):
            raise ValueError("This password is too common. Choose a less guessable one.")
        return value


class LoginRequest(BaseModel):
    """POST /v1/auth/login (AUTH-2)."""
    email: Email
    password: LoginPassword


class RefreshRequest(BaseModel):
    """POST /v1/auth/refresh (AUTH-6). Body, not a header, so the app sends
    the refresh token only to this one endpoint."""
    # Real tokens are about 43 characters; the cap rejects junk early.
    refresh_token: Annotated[str, Field(min_length=1, max_length=200)]


# --- Responses ---

class TokenResponse(BaseModel):
    """Returned by register, login and refresh."""
    access_token: str
    refresh_token: str
    # The standard OAuth name for "send it as Authorization: Bearer <token>".
    token_type: str = "bearer"
    # Seconds until the access token expires, so the app knows when to
    # refresh without decoding the JWT itself.
    expires_in: int


class MeResponse(BaseModel):
    """GET /v1/me (SET-1). Built explicitly in the route, because
    sign_in_methods comes from auth_identities, not from the User row."""
    id: uuid.UUID
    email: str
    display_name: str
    created_at: datetime
    sign_in_methods: list[str]