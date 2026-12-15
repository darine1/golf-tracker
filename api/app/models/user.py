# users table: one row per account (AUTH-1, AUTH-2).
# Sign-in methods (password, Google, Apple) will live in auth_identities,
# so one user can have several.

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        # Emails are stored lowercase (the sign-up code lowercases them),
        # which makes the unique constraint case-insensitive in practice.
        # This CHECK is the safety net: the DB rejects "Darin@Gmail.com".
        # Final name via the naming convention: ck_users_email_lowercase.
        CheckConstraint("email = lower(email)", name="email_lowercase"),
    )

    # In SQLAlchemy 2 the type hint sets nullability:
    #   Mapped[str] -> NOT NULL,  Mapped[str | None] -> nullable.

    # UUID primary key (native UUID type in Postgres). Generated in Python,
    # so the ID is known before the row is saved.
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)

    # 320 = maximum length of an email address. Not hashed: it must be
    # searchable and unique.
    email: Mapped[str] = mapped_column(String(320), unique=True)

    # 50 is our own limit; the requirements don't set one.
    display_name: Mapped[str] = mapped_column(String(50))

    # Argon2id hash, never the password itself (AUTH-2).
    # NULL for accounts that only use Google or Apple sign-in.
    password_hash: Mapped[str | None] = mapped_column(String(255))

    # Timezone-aware timestamp, filled in by Postgres itself (now()).
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )