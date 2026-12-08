from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.chunk import DocumentChunk
from app.models.document import Document


class ChunkRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        chunk: DocumentChunk,
    ) -> DocumentChunk:
        self.db.add(chunk)
        await self.db.commit()
        await self.db.refresh(chunk)

        return chunk

    async def create_many(
        self,
        chunks: list[DocumentChunk],
    ) -> list[DocumentChunk]:
        self.db.add_all(chunks)
        await self.db.commit()

        for chunk in chunks:
            await self.db.refresh(chunk)

        return chunks

    async def get_by_document(
        self,
        document_id: UUID,
    ) -> list[DocumentChunk]:
        result = await self.db.execute(
            select(DocumentChunk)
            .where(
                DocumentChunk.document_id == document_id
            )
            .order_by(DocumentChunk.chunk_index)
        )

        return list(result.scalars().all())

    async def delete_by_document(
        self,
        document_id: UUID,
    ) -> None:
        await self.db.execute(
            delete(DocumentChunk).where(
                DocumentChunk.document_id == document_id
            )
        )

        await self.db.commit()

    async def search_similar(
        self,
        query_embedding: list[float],
        owner_id: UUID,
        limit: int = 5,
        document_id: UUID | None = None,
    ) -> list[tuple[DocumentChunk, float]]:
        """
        Retrieve the most semantically similar chunks
        belonging to the specified document owner.

        Returns:
            A list of (chunk, similarity_score) tuples,
            ordered from most similar to least similar.
        """
        if len(query_embedding) != 384:
            raise ValueError(
                "Query embedding must contain 384 dimensions."
            )

        if limit < 1:
            raise ValueError(
                "Search limit must be greater than zero."
            )

        distance = DocumentChunk.embedding.cosine_distance(
            query_embedding
        )

        similarity = (1.0 - distance).label(
            "similarity_score"
        )

        statement = (
            select(DocumentChunk, similarity)
            .join(
                Document,
                Document.id == DocumentChunk.document_id,
            )
            .where(
                Document.owner_id == owner_id,
                DocumentChunk.embedding.is_not(None),
            )
        )

        if document_id is not None:
            statement = statement.where(
                DocumentChunk.document_id == document_id
            )

        statement = (
            statement
            .order_by(distance)
            .limit(limit)
        )

        result = await self.db.execute(statement)

        return [
            (chunk, float(score))
            for chunk, score in result.all()
        ]

    async def get_by_document_indices(
        self,
        document_id: UUID,
        chunk_indices: list[int],
    ) -> list[DocumentChunk]:

        if not chunk_indices:
            return []

        result = await self.db.execute(
            select(DocumentChunk)
            .where(
                DocumentChunk.document_id == document_id,
                DocumentChunk.chunk_index.in_(chunk_indices),
            )
            .order_by(DocumentChunk.chunk_index)
        )

        return list(result.scalars().all())