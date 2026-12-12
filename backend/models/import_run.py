"""Map inventory import attempts to PostgreSQL."""

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Identity, Text, func
from sqlalchemy import Enum as SqlEnum
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from backend.models.base import Base
from backend.schemas.inventory import ImportStatus


class ImportRun(Base):
    """Record one inventory import attempt submitted by a user.

    The same file hash can appear in multiple runs. Counts are absent until
    a preview is available, and the temporary path can be removed after use.
    """

    __tablename__ = "import_runs"

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    filename: Mapped[str] = mapped_column(Text)
    file_hash: Mapped[str] = mapped_column(Text)
    catalog_hash: Mapped[str | None] = mapped_column(Text)
    status: Mapped[ImportStatus] = mapped_column(
        SqlEnum(
            ImportStatus,
            name="import_run_status",
            native_enum=False,
            create_constraint=True,
            values_callable=lambda statuses: [status.value for status in statuses],
        ),
        server_default=ImportStatus.PENDING.value,
    )
    counts: Mapped[dict[str, int] | None] = mapped_column(JSONB(none_as_null=True))
    error: Mapped[str | None] = mapped_column(Text)
    temporary_path: Mapped[str | None] = mapped_column(Text)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("public.users.id"), index=True
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
