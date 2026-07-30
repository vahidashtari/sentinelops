from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Response returned when the API process is ready."""

    status: Literal["ok"]
    service: str
    version: str
