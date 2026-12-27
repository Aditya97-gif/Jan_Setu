"""Jan Setu · Common Pydantic schemas."""
from __future__ import annotations
from typing import Any
from pydantic import BaseModel


class Citation(BaseModel):
    doc_id: str
    page: int = 0
    clause_ref: str = ""
    quote_span: str = ""


class JobResponse(BaseModel):
    id: str
    status: str
    message: str = ""


class ErrorResponse(BaseModel):
    error: str
    message: str


class PaginatedResponse(BaseModel):
    items: list[Any]
    total: int
    page: int
    limit: int


class HealthResponse(BaseModel):
    app: str
    status: str
    services: dict[str, Any]
