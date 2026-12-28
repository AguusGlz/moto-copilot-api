from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base de los modelos. Alembic compara las tablas con su metadata."""
