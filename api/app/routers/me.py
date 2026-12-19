"""
The logged-in user's own account (SET-1). PATCH and DELETE /v1/me
(display name, AUTH-8 account deletion) come in a later step.
"""
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.auth_identity import AuthIdentity
from app.models.user import User
from app.schemas.auth import MeResponse

router = APIRouter(prefix="/me", tags=["me"])


# "" (not "/") so the full path is exactly /v1/me, with no trailing slash.
@router.get("", response_model=MeResponse)
def read_me(
    user: User = Depends(get_current_user),  # 401 before this runs if no valid token
    db: Session = Depends(get_db),
) -> MeResponse:
    # FastAPI gives the route and get_current_user the same db session
    # within one request, so this is one connection, not two.
    methods = db.scalars(
        select(AuthIdentity.provider)
        .where(AuthIdentity.user_id == user.id)  # only this user's rows (SEC-6)
        .order_by(AuthIdentity.provider)
    ).all()

    return MeResponse(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        created_at=user.created_at,
        sign_in_methods=list(methods),
    )