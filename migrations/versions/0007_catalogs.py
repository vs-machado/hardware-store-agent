"""Keep manufacturer documents separate from commercial inventory."""

from alembic import op

revision = "0007_catalogs"
down_revision = "0006_discovery_candidate"


def upgrade() -> None:
    """Track immutable PDF uploads and their original page numbers."""
    op.execute("""
        CREATE TABLE catalogs (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            brand text NOT NULL,
            edition text NOT NULL,
            source_url text NOT NULL,
            sha256 text NOT NULL,
            storage_key text NOT NULL UNIQUE,
            uploaded_by bigint NOT NULL REFERENCES users(id),
            created_at timestamptz NOT NULL DEFAULT now(),
            status text NOT NULL DEFAULT 'pending'
                CHECK (status IN ('pending','ready','failed')),
            page_count integer,
            pages_without_text integer,
            UNIQUE (brand, sha256)
        )
    """)
    op.execute("""
        CREATE TABLE catalog_pages (
            catalog_id bigint NOT NULL REFERENCES catalogs(id) ON DELETE CASCADE,
            page_number integer NOT NULL CHECK (page_number > 0),
            content text NOT NULL,
            PRIMARY KEY (catalog_id, page_number)
        )
    """)


def downgrade() -> None:
    """Remove catalog metadata and extracted text without touching inventory."""
    op.drop_table("catalog_pages")
    op.drop_table("catalogs")
