"""Pydantic request/response models for the FastAPI layer."""

from pydantic import BaseModel


class QueryRequest(BaseModel):
    session_id: str
    question: str


class Citation(BaseModel):
    ticker: str
    doc_type: str
    fiscal_period: str
    section: str
    page: int | None = None


class QueryResponse(BaseModel):
    answer: str
    citations: list[Citation]
    low_confidence: bool
    used_web_fallback: bool
