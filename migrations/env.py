"""Configure Alembic for PostgreSQL using the standard libpq environment."""

from alembic import context
from sqlalchemy import create_engine, pool

POSTGRES_URL = "postgresql+psycopg://"


def run_migrations_offline() -> None:
    """Emit migration SQL without connecting to the database."""
    context.configure(url=POSTGRES_URL, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Apply migrations using the PostgreSQL connection from the environment."""
    engine = create_engine(POSTGRES_URL, poolclass=pool.NullPool)
    with engine.connect() as connection:
        context.configure(connection=connection)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
