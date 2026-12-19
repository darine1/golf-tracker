"""
Shared route dependencies. get_current_user protects any endpoint that
needs a logged-in user: add `user: User = Depends(get_current_user)`.
"""
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.user import User

# Reads "Authorization: Bearer <token>". It also adds the "Authorize"
# button to /docs. auto_error=False means a missing header gives us None
# instead of FastAPI's own 403, so every failure below is the same 401.
bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """The logged-in user, or a 401 for any missing/invalid/expired token."""
    # decode_access_token returns None for a bad signature, expired token,
    # missing claim or garbage: we don't care which.
    user_id = decode_access_token(credentials.credentials) if credentials else None

    # Load the user even though the token is valid: the account may have
    # been deleted since the token was issued (AUTH-8).
    user = db.get(User, user_id) if user_id else None

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user