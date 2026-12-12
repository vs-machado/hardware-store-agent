"""Keep one durable job per current product identity."""

from alembic import op

revision = "0005_enrichment_jobs"
down_revision = "0004_create_import_runs"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Queue pending inventory, including products imported before this migration."""
    op.execute("LOCK TABLE products IN SHARE ROW EXCLUSIVE MODE")
    op.execute("""
        CREATE TABLE enrichment_jobs (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            product_id bigint NOT NULL UNIQUE REFERENCES products ON DELETE CASCADE,
            input_hash text NOT NULL,
            status text NOT NULL DEFAULT 'queued'
                CHECK (status IN ('queued', 'running', 'ready', 'failed')),
            attempts integer NOT NULL DEFAULT 0,
            next_attempt_at timestamptz NOT NULL DEFAULT now(),
            lease_until timestamptz,
            error text,
            queries text[],
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CHECK ((status = 'running') = (lease_until IS NOT NULL))
        )
    """)
    op.execute("""
        CREATE INDEX enrichment_due ON enrichment_jobs
        (coalesce(lease_until, next_attempt_at), id) WHERE status IN ('queued','running')
    """)
    op.execute("""
        CREATE FUNCTION enrichment_input(description text, gtin text) RETURNS text
        LANGUAGE sql IMMUTABLE AS $$
            SELECT encode(sha256(convert_to(jsonb_build_array(description, gtin)::text,
                                            'UTF8')), 'hex')
        $$
    """)
    op.execute("""
        INSERT INTO enrichment_jobs(product_id, input_hash)
        SELECT id, enrichment_input(original_description, gtin) FROM products
        WHERE active AND enrichment_status = 'pending'
    """)
    op.execute("""
        CREATE FUNCTION sync_enrichment_job() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            DELETE FROM enrichment_jobs WHERE product_id = NEW.id;
            IF NEW.active AND NEW.enrichment_status = 'pending' THEN
                INSERT INTO enrichment_jobs(product_id, input_hash)
                VALUES (NEW.id, enrichment_input(NEW.original_description, NEW.gtin));
            END IF;
            RETURN NULL;
        END $$
    """)
    op.execute("""
        CREATE TRIGGER queue_new_product AFTER INSERT ON products
        FOR EACH ROW WHEN (NEW.active AND NEW.enrichment_status = 'pending')
        EXECUTE FUNCTION sync_enrichment_job()
    """)
    op.execute("""
        CREATE TRIGGER queue_changed_product AFTER UPDATE ON products FOR EACH ROW
        WHEN (OLD.active <> NEW.active OR OLD.original_description <> NEW.original_description
              OR OLD.gtin IS DISTINCT FROM NEW.gtin
              OR OLD.enrichment_status <> NEW.enrichment_status)
        EXECUTE FUNCTION sync_enrichment_job()
    """)


def downgrade() -> None:
    """Remove job automation and queued work without changing inventory."""
    op.execute("DROP TRIGGER queue_changed_product ON products")
    op.execute("DROP TRIGGER queue_new_product ON products")
    op.execute("DROP FUNCTION sync_enrichment_job()")
    op.execute("DROP FUNCTION enrichment_input(text, text)")
    op.drop_table("enrichment_jobs")
