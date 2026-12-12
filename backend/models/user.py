"""Map application users and their roles to PostgreSQL."""

from sqlalchemy import BigInteger, Boolean, CheckConstraint, Identity, Text, true
from sqlalchemy.orm import Mapped, mapped_column

from backend.models.base import Base


class User(Base):
    """Store a local user's credentials and authorization role."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('admin', 'user')", name="ck_users_role"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    username: Mapped[str] = mapped_column(Text, unique=True)
    password_hash: Mapped[str] = mapped_column(Text)
    role: Mapped[str] = mapped_column(Text)
    active: Mapped[bool] = mapped_column(Boolean, server_default=true())
