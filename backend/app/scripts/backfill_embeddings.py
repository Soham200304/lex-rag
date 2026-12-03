import asyncio

from sqlalchemy import select

from app.db.database import SessionLocal
from app.models.chunk import DocumentChunk
from app.services.embedding_service import EmbeddingService


BATCH_SIZE = 32


async def main() -> None:
    embedding_service = EmbeddingService()
    processed = 0

    async with SessionLocal() as db:
        while True:
            result = await db.execute(
                select(DocumentChunk)
                .where(DocumentChunk.embedding.is_(None))
                .order_by(
                    DocumentChunk.document_id,
                    DocumentChunk.chunk_index,
                )
                .limit(BATCH_SIZE)
            )

            chunks = list(result.scalars().all())

            if not chunks:
                break

            embeddings = embedding_service.embed_texts(
                [chunk.content for chunk in chunks]
            )

            for chunk, embedding in zip(
                chunks,
                embeddings,
                strict=True,
            ):
                chunk.embedding = embedding

            await db.commit()

            processed += len(chunks)
            print(f"Embedded {processed} chunks in this run.")

    print(f"Backfill complete. Newly embedded chunks: {processed}")


if __name__ == "__main__":
    asyncio.run(main())