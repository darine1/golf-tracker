# Import every model here. Alembic imports this package, which registers
# all tables on Base.metadata. A model missing from this file never gets
# a migration.

from app.models.user import User

__all__ = ["User"]