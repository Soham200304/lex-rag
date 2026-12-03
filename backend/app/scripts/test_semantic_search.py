import asyncio
from uuid import UUID

from app.db.database import SessionLocal
from app.repositories.chunk_repository import ChunkRepository
from app.services.embedding_service import EmbeddingService
from app.services.retrieval_service import RetrievalService


# Existing owner ID from your test data.
OWNER_ID = UUID(
    "6d3085c2-c58c-4240-84e1-cbc6cb3a6a2d"
)

# Existing processed document containing 74 chunks.
DOCUMENT_ID = UUID(
    "3b3aacfc-aab4-4d5e-923f-4d27b7bfcb0e"
)


async def main() -> None:
    async with SessionLocal() as db:
        chunk_repository = ChunkRepository(db)

        retrieval_service = RetrievalService(
            chunk_repository=chunk_repository,
            embedding_service=EmbeddingService(),
        )

        results = await retrieval_service.search(
            query="What is discussed in this legal document?",
            owner_id=OWNER_ID,
            document_id=DOCUMENT_ID,
            limit=5,
        )

        if not results:
            print("No matching chunks found.")
            return

        for index, result in enumerate(results, start=1):
            print(f"\nResult {index}")
            print(f"Document: {result['document_id']}")
            print(f"Page: {result['page_number']}")
            print(
                f"Similarity: {result['similarity_score']:.4f}"
            )
            print(f"Content: {result['content'][:300]}")


if __name__ == "__main__":
    asyncio.run(main())