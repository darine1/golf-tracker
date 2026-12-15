"""
AuthIdentity: one row per way a user can sign in (AUTH-1 to AUTH-5, SET-1).

A user can have several identities: password, Google, Apple. Keeping these
out of the users table means adding Google sign-in later is a new row, not
a schema change, and /v1/me can list "linked sign-in methods" from here.
"""
import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class AuthIdentity(Base):
    __tablename__ = "auth_identities"
    __table_args__ = (
        # One provider account maps to exactly one of our users, so the same
        # Google account can't end up attached to two users.
        UniqueConstraint("provider", "provider_subject"),
        # Only the providers we support. The naming convention in base.py
        # turns this into ck_auth_identities_provider_valid.
        CheckConstraint(
            "provider IN ('password', 'google', 'apple')",
            name="provider_valid",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)

    # CASCADE: deleting a user deletes their identities in the database
    # itself (AUTH-8). index=True because we look identities up by user.
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )

    # "password", "google" or "apple".
    provider: Mapped[str] = mapped_column(String(20))

    # The provider's stable ID for this person: Google/Apple's "sub" claim,
    # or our own user id (as text) for password accounts. Never the email,
    # because emails can change and subjects don't.
    provider_subject: Mapped[str] = mapped_column(String(255))

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )