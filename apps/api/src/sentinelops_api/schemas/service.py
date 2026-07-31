import uuid
from datetime import datetime
from enum import StrEnum
from typing import Annotated, Self

from pydantic import (
    AnyHttpUrl,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

ServiceName = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=120),
]


class ServiceCreate(BaseModel):
    """Validated input for registering a monitored service."""

    model_config = ConfigDict(extra="forbid")

    name: ServiceName
    url: AnyHttpUrl = Field(max_length=2048)
    check_interval_seconds: int = Field(default=60, ge=10, le=86_400)

    @field_validator("url")
    @classmethod
    def reject_url_credentials(cls, url: AnyHttpUrl) -> AnyHttpUrl:
        if url.username is not None or url.password is not None:
            raise ValueError("URL credentials are not allowed.")
        return url


class ServiceUpdate(BaseModel):
    """Validated partial update for a monitored service."""

    model_config = ConfigDict(extra="forbid")

    name: ServiceName | None = None
    url: AnyHttpUrl | None = Field(default=None, max_length=2048)
    check_interval_seconds: int | None = Field(default=None, ge=10, le=86_400)
    is_active: bool | None = None

    @field_validator("url")
    @classmethod
    def reject_url_credentials(cls, url: AnyHttpUrl | None) -> AnyHttpUrl | None:
        if url is not None and (url.username is not None or url.password is not None):
            raise ValueError("URL credentials are not allowed.")
        return url

    @model_validator(mode="after")
    def require_non_null_update(self) -> Self:
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided.")

        if any(getattr(self, field) is None for field in self.model_fields_set):
            raise ValueError("Updated fields cannot be null.")

        return self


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


class ServiceStatus(StrEnum):
    """Current dashboard state derived from activity and the latest check."""

    UP = "up"
    DOWN = "down"
    PAUSED = "paused"
    UNKNOWN = "unknown"


class ServiceOverviewRead(ServiceRead):
    """Dashboard-ready service state with its latest monitoring values."""

    current_status: ServiceStatus
    last_checked_at: datetime | None
    last_response_time_ms: int | None
    last_status_code: int | None
