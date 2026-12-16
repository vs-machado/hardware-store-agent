"""Preserve existing knowledge and queue E5-large enrichment."""

from alembic import op

revision = "0011_large_knowledge"
down_revision = "0010_seller_feedback"


def upgrade() -> None:
    """Keep previous vectors readable during the rebuild."""
    op.execute("""
        ALTER TABLE product_knowledge ALTER COLUMN embedding TYPE vector;
        ALTER TABLE product_knowledge ADD CONSTRAINT knowledge_embedding_dimensions
            CHECK (vector_dims(embedding) IN (384, 1024));
        DELETE FROM knowledge_jobs;
        INSERT INTO knowledge_jobs(product_id)
        SELECT id FROM products WHERE active;
    """)


def downgrade() -> None:
    """Requeue incompatible derived snapshots for the old worker."""
    op.execute("""
        INSERT INTO knowledge_jobs(product_id)
        SELECT k.product_id FROM product_knowledge k
        JOIN products p ON p.id=k.product_id
        WHERE p.active AND vector_dims(k.embedding) <> 384
        ON CONFLICT (product_id) DO UPDATE
        SET attempts=0, due=now(), error=NULL;
        DELETE FROM product_knowledge WHERE vector_dims(embedding) <> 384;
        ALTER TABLE product_knowledge DROP CONSTRAINT knowledge_embedding_dimensions;
        ALTER TABLE product_knowledge ALTER COLUMN embedding TYPE vector(384);
    """)
