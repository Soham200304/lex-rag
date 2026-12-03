from uuid import UUID

from pydantic import BaseModel, Field

class SearchRequest(BaseModel):
    query: str = Field(
        min_length=1,
        max_length=2000,
    )

    document_id: UUID | None = None

    limit: int = Field(
        default=5,
        ge=1,
        le=20,
    )

class SearchResult(BaseModel):
    chunk_id: UUID
    document_id: UUID
    content: str
    page_number: int | None
    chunk_index: int
    similarity_score: float

class SearchResponse(BaseModel):
    query: str
    total: int
    results: list[SearchResult]