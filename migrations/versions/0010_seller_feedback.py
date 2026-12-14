"""Keep attributed feedback separate from verified inventory knowledge."""

from alembic import op

revision = "0010_seller_feedback"
down_revision = "0009_product_knowledge"


def upgrade() -> None:
    """Track disputes and independently reviewed local vocabulary per identity."""
    op.execute("""
        CREATE TABLE seller_feedback (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            product_id bigint NOT NULL REFERENCES products ON DELETE CASCADE,
            input_hash text NOT NULL,
            seller_id bigint NOT NULL REFERENCES users,
            turn_id text NOT NULL CHECK (length(turn_id) BETWEEN 1 AND 160),
            kind text NOT NULL CHECK (kind IN ('dispute','synonym')),
            observation text NOT NULL CHECK (length(observation) BETWEEN 1 AND 400),
            created_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE(seller_id, turn_id, product_id, kind)
        );
        CREATE TABLE feedback_reviews (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            feedback_id bigint NOT NULL REFERENCES seller_feedback ON DELETE CASCADE,
            reviewer_id bigint NOT NULL REFERENCES users,
            decision text NOT NULL CHECK (decision IN ('corroborated','rejected','superseded')),
            justification text NOT NULL CHECK (length(trim(justification)) BETWEEN 1 AND 500),
            created_at timestamptz NOT NULL DEFAULT now()
        );
        CREATE INDEX feedback_for_product ON seller_feedback(product_id,input_hash,id DESC);
        CREATE INDEX feedback_latest ON feedback_reviews(feedback_id,id DESC);
        CREATE VIEW current_product_feedback AS
        SELECT f.*,coalesce(r.decision,'pending') AS status
        FROM seller_feedback f JOIN products p ON p.id=f.product_id
        LEFT JOIN LATERAL (
            SELECT decision FROM feedback_reviews WHERE feedback_id=f.id ORDER BY id DESC LIMIT 1
        ) r ON true
        WHERE p.active AND f.input_hash=enrichment_input(p.original_description,p.gtin);
    """)


def downgrade() -> None:
    """Remove observations and their audit trail."""
    op.execute("""
        DROP VIEW current_product_feedback;
        DROP TABLE feedback_reviews, seller_feedback;
    """)
