"""SQLAlchemy declarative base for all ORM models.

All models inherit from this Base class. Importing this module ensures
the declarative base is available for model registration and Alembic migrations.
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""

    pass
