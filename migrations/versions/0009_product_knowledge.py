"""Schedule semantic enrichment independently of web discovery."""

from alembic import op

revision = "0009_product_knowledge"
down_revision = "0008_search_results"


def upgrade() -> None:
    """Keep one current snapshot and fence stale in-flight generations."""
    op.execute("""
        CREATE TABLE product_knowledge (
            product_id bigint PRIMARY KEY REFERENCES products ON DELETE CASCADE,
            input_hash text NOT NULL,
            content_hash text NOT NULL,
            payload jsonb NOT NULL,
            embedding vector(384) NOT NULL,
            model text NOT NULL,
            updated_at timestamptz NOT NULL DEFAULT now()
        );
        CREATE TABLE knowledge_jobs (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            product_id bigint UNIQUE NOT NULL REFERENCES products ON DELETE CASCADE,
            attempts integer NOT NULL DEFAULT 0,
            due timestamptz NOT NULL DEFAULT now(),
            error text
        );
        CREATE INDEX knowledge_due ON knowledge_jobs(due, id) WHERE attempts < 3;
        CREATE FUNCTION queue_knowledge() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            DELETE FROM knowledge_jobs WHERE product_id=NEW.id;
            DELETE FROM product_knowledge WHERE product_id=NEW.id;
            IF NEW.active THEN
                INSERT INTO knowledge_jobs(product_id) VALUES (NEW.id);
            END IF;
            RETURN NULL;
        END $$;
        CREATE TRIGGER knowledge_new AFTER INSERT ON products
            FOR EACH ROW WHEN (NEW.active) EXECUTE FUNCTION queue_knowledge();
        CREATE TRIGGER knowledge_change AFTER UPDATE ON products FOR EACH ROW
            WHEN (OLD.active <> NEW.active OR
                  OLD.original_description <> NEW.original_description OR
                  OLD.gtin IS DISTINCT FROM NEW.gtin OR
                  OLD.enrichment IS DISTINCT FROM NEW.enrichment OR
                  OLD.enrichment_status <> NEW.enrichment_status)
            EXECUTE FUNCTION queue_knowledge();
        CREATE FUNCTION refresh_discovered_knowledge() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            DELETE FROM knowledge_jobs WHERE product_id=NEW.product_id;
            INSERT INTO knowledge_jobs(product_id) VALUES (NEW.product_id);
            RETURN NULL;
        END $$;
        CREATE TRIGGER knowledge_discovered AFTER UPDATE ON enrichment_jobs
            FOR EACH ROW WHEN (NEW.status IN ('ready','failed') AND
                (OLD.status <> NEW.status OR OLD.candidate IS DISTINCT FROM NEW.candidate))
            EXECUTE FUNCTION refresh_discovered_knowledge();
        INSERT INTO knowledge_jobs(product_id) SELECT id FROM products WHERE active;
    """)


def downgrade() -> None:
    """Remove derived knowledge without changing ERP or documented facts."""
    op.execute("""
        DROP TRIGGER knowledge_discovered ON enrichment_jobs;
        DROP FUNCTION refresh_discovered_knowledge();
        DROP TRIGGER knowledge_change ON products;
        DROP TRIGGER knowledge_new ON products;
        DROP FUNCTION queue_knowledge();
        DROP TABLE knowledge_jobs, product_knowledge;
    """)
