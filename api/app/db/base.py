# Base class for all ORM models. Its `metadata` is the registry of every
# table; Alembic compares it with the real database to build migrations.

from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

# Predictable constraint names (e.g. uq_users_email) instead of names
# Postgres invents. Later migrations that drop or alter a constraint need
# to know its exact name, so this must be set before the first migration.
#   ix = index, uq = unique, ck = check, fk = foreign key, pk = primary key
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)