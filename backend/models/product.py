"""Map the product catalog to PostgreSQL."""

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    Identity,
    Numeric,
    Text,
    UniqueConstraint,
    false,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from backend.models.base import Base


class Product(Base):
    """Store inventory data and optional enrichment for one ERP product."""

    __tablename__ = "products"
    __table_args__ = (
        UniqueConstraint("internal_code", name="uq_products_internal_code"),
        CheckConstraint("price >= 0", name="ck_products_price_nonnegative"),
        CheckConstraint("NOT active OR quantity > 0", name="ck_products_active_stock"),
        CheckConstraint(
            "enrichment_status IN ('pending', 'enriched', 'failed')",
            name="ck_products_enrichment_status",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    internal_code: Mapped[str] = mapped_column(Text)
    gtin: Mapped[str | None] = mapped_column(Text, index=True)
    original_description: Mapped[str] = mapped_column(Text)
    unit: Mapped[str | None] = mapped_column(Text)
    price: Mapped[Decimal] = mapped_column(Numeric)
    quantity: Mapped[Decimal] = mapped_column(Numeric)
    active: Mapped[bool] = mapped_column(Boolean, server_default=false())
    enrichment: Mapped[dict[str, Any]] = mapped_column(
        JSONB, server_default=text("'{}'::jsonb")
    )
    enrichment_status: Mapped[str] = mapped_column(Text, server_default="pending")
    semantic_text: Mapped[str | None] = mapped_column(Text)
    content_hash: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    enriched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
