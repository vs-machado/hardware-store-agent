"""Provide PostgreSQL sessions for API requests and worker jobs."""

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

# psycopg reads PGHOST, PGPORT, PGDATABASE, PGUSER and PGPASSWORD from libpq.
engine = create_engine("postgresql+psycopg://", pool_pre_ping=True)
SessionFactory = sessionmaker(bind=engine)


def get_session() -> Iterator[Session]:
    """Yield a request-scoped session and close it without committing automatically."""
    with SessionFactory() as session:
        yield session
