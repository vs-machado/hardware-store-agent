"""Enable the pgvector extension in the application database."""

from alembic import op

revision = "0001_enable_vector"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Enable vector, accepting an extension installed before Alembic."""
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")


def downgrade() -> None:
    """Keep vector because this revision may not own the existing extension."""
