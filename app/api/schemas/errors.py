"""Error body for the HTTP API."""

from typing import Literal

from pydantic import BaseModel, Field

ErrorCode = Literal[
    "invalid_parameters",
    "not_found",
    "insufficient_history",
    "model_unavailable",
    "internal_error",
]


class ErrorDetail(BaseModel):
    """Machine-readable code and a non-empty message."""

    code: ErrorCode
    message: str = Field(min_length=1)


class ErrorBody(BaseModel):
    """HTTP error document."""

    detail: ErrorDetail
