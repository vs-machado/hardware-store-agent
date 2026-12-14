"""Record explicit, scoped observations for the single-store inventory."""

from sqlalchemy import text
from sqlalchemy.orm import Session


def record_feedback(
    session: Session,
    *,
    seller_id: int,
    turn_id: str,
    product_id: int,
    input_hash: str,
    kind: str,
    observation: str,
) -> int | None:
    """Record a short correction once for the exact product shown in the turn.

    The caller supplies the authenticated seller and a sanitized observation.
    Return None for duplicate turns, inactive sellers or outdated matches.
    """
    observation = observation.strip()
    if kind == "synonym" and len(observation) > 120:
        raise ValueError("Synonym too long")
    return session.scalar(
        text("""
        INSERT INTO seller_feedback(product_id,input_hash,seller_id,turn_id,kind,observation)
        SELECT p.id,:input_hash,u.id,:turn_id,:kind,:observation
        FROM products p JOIN users u ON u.id=:seller_id
        WHERE u.active AND p.id=:product_id AND p.active
          AND enrichment_input(p.original_description,p.gtin)=:input_hash
        ON CONFLICT DO NOTHING RETURNING id
    """),
        dict(
            seller_id=seller_id,
            product_id=product_id,
            turn_id=turn_id,
            input_hash=input_hash,
            kind=kind,
            observation=observation,
        ),
    )


def review_feedback(
    session: Session,
    *,
    feedback_id: int,
    reviewer_id: int,
    decision: str,
    justification: str,
) -> None:
    """Append a review by another administrator and refresh affected vocabulary.

    Technical disputes remain separate until supported by reviewed product evidence.
    """
    row = session.execute(
        text("""
        SELECT f.product_id,f.kind,f.status FROM current_product_feedback f
        JOIN users u ON u.id=:reviewer AND u.role='admin' AND u.active
        JOIN products p ON p.id=f.product_id
        WHERE f.id=:feedback AND f.seller_id<>u.id FOR UPDATE OF p
    """),
        dict(reviewer=reviewer_id, feedback=feedback_id),
    ).one_or_none()
    if row is None:
        raise ValueError("Independent review of current feedback required")
    session.execute(
        text("""
        INSERT INTO feedback_reviews(feedback_id,reviewer_id,decision,justification)
        VALUES (:feedback,:reviewer,:decision,:reason)
    """),
        dict(
            feedback=feedback_id,
            reviewer=reviewer_id,
            decision=decision,
            reason=justification,
        ),
    )
    if row.kind == "synonym" and (row.status == "corroborated") != (
        decision == "corroborated"
    ):
        params = {"id": row.product_id}
        session.execute(text("DELETE FROM knowledge_jobs WHERE product_id=:id"), params)
        if decision != "corroborated":
            session.execute(
                text("DELETE FROM product_knowledge WHERE product_id=:id"), params
            )
        session.execute(
            text("INSERT INTO knowledge_jobs(product_id) VALUES (:id)"), params
        )
