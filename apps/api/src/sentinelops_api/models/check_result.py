import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from sentinelops_api.database import Base


class CheckResult(Base):
    """One persisted outcome from checking a monitored service."""

    __tablename__ = "check_results"
    __table_args__ = (
        CheckConstraint(
            "status IN ('success', 'failure')",
            name="ck_check_results_status",
        ),
        CheckConstraint(
            "response_time_ms >= 0",
            name="ck_check_results_response_time_non_negative",
        ),
        Index(
            "ix_check_results_service_checked_at",
            "service_id",
            "checked_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
    )
    service_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("services.id", ondelete="CASCADE"),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    status_code: Mapped[int | None] = mapped_column(Integer)
    response_time_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    error_message: Mapped[str | None] = mapped_column(String(500))
    checked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
