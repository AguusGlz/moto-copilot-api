from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base for the models. Alembic compares the tables with its metadata."""
