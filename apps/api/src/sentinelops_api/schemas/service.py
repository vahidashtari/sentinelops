import uuid
from datetime import datetime
from typing import Annotated

from pydantic import AnyHttpUrl, BaseModel, ConfigDict, Field, StringConstraints

ServiceName = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=120),
]


class ServiceCreate(BaseModel):
    """Validated input for registering a monitored service."""

    name: ServiceName
    url: AnyHttpUrl
    check_interval_seconds: int = Field(default=60, ge=10, le=86_400)


class ServiceRead(BaseModel):
    """Public representation of a registered monitored service."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    url: AnyHttpUrl
    check_interval_seconds: int
    is_active: bool
    created_at: datetime
    updated_at: datetime
