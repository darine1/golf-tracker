# Import every model here. Alembic imports this package, which registers
# all tables on Base.metadata. A model missing from this file never gets
# a migration.

from app.models.user import User

from app.models.auth_identity import AuthIdentity  # noqa: F401
from app.models.refresh_token import RefreshToken  # noqa: F401

__all__ = ["User"]