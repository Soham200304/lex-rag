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

    async def expand_context(
        self,
        retrieved_chunks: list[dict],
        window_size: int = 1,
        max_chunks: int = 15,
    ) -> list[dict]:

        if not retrieved_chunks:
            return []

        # Group semantic matches by document.
        grouped = {}

        for chunk in retrieved_chunks:
            document_id = chunk["document_id"]

            grouped.setdefault(document_id, []).append(chunk)

        expanded = {}
        candidates = []

        # Preserve all semantic matches.
        for chunk in retrieved_chunks:
            key = chunk["chunk_id"]

            expanded[key] = {
                **chunk,
                "is_semantic_match": True,
            }

        # Identify neighbouring chunks.
        for document_id, chunks in grouped.items():

            semantic_indices = {
                chunk["chunk_index"] for chunk in chunks
            }

            neighbour_indices = set()

            for index in semantic_indices:
                for offset in range(-window_size, window_size + 1):

                    neighbour_index = index + offset

                    if neighbour_index < 0:
                        continue

                    if neighbour_index not in semantic_indices:
                        neighbour_indices.add(neighbour_index)

            if not neighbour_indices:
                continue

            neighbours = await self.chunk_repository.get_by_document_indices(
                document_id=UUID(document_id),
                chunk_indices=sorted(neighbour_indices),
            )

            # Prioritise neighbours closest to semantic matches.
            for neighbour in neighbours:

                distance = min(
                    abs(neighbour.chunk_index - index)
                    for index in semantic_indices
                )

                candidates.append({
                    "chunk_id": str(neighbour.id),
                    "document_id": str(neighbour.document_id),
                    "content": neighbour.content,
                    "page_number": neighbour.page_number,
                    "chunk_index": neighbour.chunk_index,
                    "similarity_score": None,
                    "is_semantic_match": False,
                    "_distance": distance,
                })

        candidates.sort(
            key=lambda item: (
                item["_distance"],
                item["document_id"],
                item["chunk_index"],
            )
        )

        # Add neighbours without exceeding the context limit.
        remaining = max(0, max_chunks - len(expanded))

        for candidate in candidates[:remaining]:

            key = candidate["chunk_id"]
            candidate.pop("_distance", None)

            if key not in expanded:
                expanded[key] = candidate

        # Restore document order for coherent reading.
        return sorted(
            expanded.values(),
            key=lambda item: (
                item["document_id"],
                item["chunk_index"],
            ),
        )