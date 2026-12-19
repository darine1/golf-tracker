"""
Email/password sign-up and login (AUTH-1, AUTH-2, AUTH-6, SEC-4).

Both endpoints return a fresh access token + refresh token. Refresh and
/v1/me come next (Step 4e).
"""
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    DUMMY_PASSWORD_HASH,
    create_access_token,
    hash_password,
    hash_refresh_token,
    needs_rehash,
    new_refresh_token,
    verify_password,
)
from app.db.session import get_db
from app.models.auth_identity import AuthIdentity
from app.models.refresh_token import RefreshToken
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse

# Mounted under /v1 in main.py, so these become /v1/auth/...
router = APIRouter(prefix="/auth", tags=["auth"])

# SEC-4: every login failure gets this exact message and status, whether
# the email doesn't exist, the account has no password, or the password
# is wrong. Anything more specific would reveal which emails have accounts.
INVALID_LOGIN = "Incorrect email or password."


def _issue_tokens(
    db: Session, user_id: uuid.UUID, family_id: uuid.UUID | None = None
) -> TokenResponse:
    """Create an access token and a new refresh token for user_id.

    Adds the refresh token row to the session but does NOT commit: the
    caller commits once, so the whole request succeeds or fails together.
    family_id is None for a new login (start a new family) and is passed
    in by /refresh when rotating, so the chain stays linked (SEC-7).
    """
    raw_refresh = new_refresh_token()
    db.add(
        RefreshToken(
            user_id=user_id,
            # Only the hash is stored; the raw token leaves in the response.
            token_hash=hash_refresh_token(raw_refresh),
            family_id=family_id or uuid.uuid4(),
            expires_at=datetime.now(timezone.utc)
            + timedelta(days=settings.refresh_token_days),
        )
    )
    return TokenResponse(
        access_token=create_access_token(user_id),
        refresh_token=raw_refresh,
        expires_in=settings.access_token_minutes * 60,
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(body: RegisterRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """AUTH-1: create an email/password account and log it straight in."""
    # body is already validated by RegisterRequest: email lowercased,
    # name trimmed, password 8-128 chars and not on the common list.
    user = User(
        email=body.email,
        display_name=body.display_name,
        password_hash=hash_password(body.password),
    )
    db.add(user)
    try:
        # flush() sends the INSERT now, without committing, so the unique
        # email constraint fires here and user.id is filled in. Relying on
        # the constraint (not a SELECT first) also covers two sign-ups for
        # the same email arriving at the same moment.
        db.flush()
    except IntegrityError:
        db.rollback()
        # This does reveal that the email is registered. That's normal for
        # sign-up and unavoidable without email verification (AUTH-10);
        # rate limiting (SEC-3) will limit abuse.
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    # The password sign-in method. Subject = our own user id (stable,
    # unlike the email). /v1/me lists these as "sign-in methods" (SET-1).
    db.add(AuthIdentity(user_id=user.id, provider="password", provider_subject=str(user.id)))

    tokens = _issue_tokens(db, user.id)
    db.commit()  # user + identity + refresh token saved together
    return tokens


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """AUTH-2: email + password login, with one generic error (SEC-4)."""
    # Parameterized SELECT through SQLAlchemy (SEC-5). body.email is
    # already lowercase, matching how emails are stored.
    user = db.scalar(select(User).where(User.email == body.email))

    # No such user, or a Google/Apple-only account with no password.
    # Still run one full Argon2 verify so this path takes as long as a
    # wrong password; otherwise response times reveal which emails exist.
    if user is None or user.password_hash is None:
        verify_password(DUMMY_PASSWORD_HASH, body.password)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=INVALID_LOGIN,
            headers={"WWW-Authenticate": "Bearer"},  # standard for 401
        )

    if not verify_password(user.password_hash, body.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=INVALID_LOGIN,
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Password is correct. If the hash was made with older Argon2 settings,
    # upgrade it now while we have the plain password in hand.
    if needs_rehash(user.password_hash):
        user.password_hash = hash_password(body.password)

    tokens = _issue_tokens(db, user.id)
    db.commit()  # new refresh token (and any rehash) saved together
    return tokens