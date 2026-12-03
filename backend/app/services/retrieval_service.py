from uuid import UUID

from app.models.chunk import DocumentChunk
from app.repositories.chunk_repository import ChunkRepository
from app.services.embedding_service import EmbeddingService


class RetrievalService:
    def __init__(
        self,
        chunk_repository: ChunkRepository,
        embedding_service: EmbeddingService,
    ):
        self.chunk_repository = chunk_repository
        self.embedding_service = embedding_service

    async def search(
        self,
        query: str,
        owner_id: UUID,
        limit: int = 5,
        document_id: UUID | None = None,
    ) -> list[dict]:
        """
        Generate a query embedding and retrieve relevant chunks.
        """
        if not query or not query.strip():
            raise ValueError(
                "Search query cannot be empty."
            )

        query_embedding = self.embedding_service.embed_text(
            query.strip()
        )

        matches = await self.chunk_repository.search_similar(
            query_embedding=query_embedding,
            owner_id=owner_id,
            limit=limit,
            document_id=document_id,
        )

        return [
            {
                "chunk_id": str(chunk.id),
                "document_id": str(chunk.document_id),
                "content": chunk.content,
                "page_number": chunk.page_number,
                "chunk_index": chunk.chunk_index,
                "similarity_score": score,
            }
            for chunk, score in matches
        ]