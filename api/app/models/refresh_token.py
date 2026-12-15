"""
RefreshToken: one row per refresh token we've issued (AUTH-6, AUTH-7, SEC-7).

The raw token goes to the app once and is never stored. We keep only its
SHA-256 hash, so a leaked database can't be used to log in as anyone.
"""
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)

    # CASCADE so deleting the user removes their tokens (AUTH-8).
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )

    # SHA-256 as hex is always exactly 64 characters. Unique because /refresh
    # looks a token up by its hash, and two tokens must never collide.
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)

    # Every rotation keeps the same family_id. If an already-used token is
    # presented again, it was stolen or replayed, so we revoke the whole
    # family (SEC-7). Indexed because that revoke filters on it.
    family_id: Mapped[uuid.UUID] = mapped_column(index=True)

    # After this the token is dead even if never revoked (30 days, AUTH-6).
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    # NULL = still usable. Set on rotation, logout (AUTH-7) or family revoke.
    # "| None" is what makes the column nullable.
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )