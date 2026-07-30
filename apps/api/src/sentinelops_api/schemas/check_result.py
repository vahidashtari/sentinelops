import uuid
from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict


class CheckStatus(StrEnum):
    """Normalized health-check states stored by SentinelOps."""

    SUCCESS = "success"
    FAILURE = "failure"


class CheckResultRead(BaseModel):
    """Public representation of a persisted health-check result."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    service_id: uuid.UUID
    status: CheckStatus
    status_code: int | None
    response_time_ms: int
    error_message: str | None
    checked_at: datetime
