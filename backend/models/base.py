"""Define the shared SQLAlchemy declarative base."""

from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Share declarative metadata for application tables in the public schema."""

    metadata = MetaData(schema="public")
