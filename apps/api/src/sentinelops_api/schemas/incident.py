import uuid
from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict


class IncidentStatus(StrEnum):
    """Lifecycle states exposed by the incident API."""

    OPEN = "open"
    RESOLVED = "resolved"


class IncidentRead(BaseModel):
    """Public representation of a detected service incident."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    service_id: uuid.UUID
    status: IncidentStatus
    started_at: datetime
    resolved_at: datetime | None
