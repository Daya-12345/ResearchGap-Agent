"""
Declarative base for all SQLAlchemy models.

Every model module should import `Base` from here so that
`Base.metadata.create_all(...)` picks up every table.
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
