
from uuid import UUID

from pydantic import BaseModel, Field


class QARequest(BaseModel):

    question: str = Field(
        min_length=1,
        max_length=2000,
    )

    document_id: UUID | None = None

    limit: int = Field(
        default=5,
        ge=1,
        le=10,
    )


class QASource(BaseModel):

    source_number: int

    chunk_id: UUID

    document_id: UUID

    page_number: int | None

    chunk_index: int

    similarity_score: float | None

    is_semantic_match: bool


class QAResponse(BaseModel):

    question: str

    answer: str

    total_sources: int

    sources: list[QASource]
