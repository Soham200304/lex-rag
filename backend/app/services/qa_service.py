
from uuid import UUID

from app.repositories.chunk_repository import ChunkRepository
from app.services.embedding_service import EmbeddingService
from app.services.llm_service import LLMService
from app.services.retrieval_service import RetrievalService


class QAService:

    def __init__(
        self,
        chunk_repository: ChunkRepository,
        embedding_service: EmbeddingService,
        llm_service: LLMService,
    ):
        self.retrieval_service = RetrievalService(
            chunk_repository=chunk_repository,
            embedding_service=embedding_service,
        )

        self.llm_service = llm_service

    async def ask(
        self,
        question: str,
        owner_id: UUID,
        limit: int = 5,
        document_id: UUID | None = None,
    ) -> dict:

        # Step 1: Retrieve semantic matches.
        retrieved_chunks = await self.retrieval_service.search(
            query=question,
            owner_id=owner_id,
            limit=limit,
            document_id=document_id,
        )

        # Step 2: Handle empty retrieval.
        if not retrieved_chunks:
            return {
                "answer": (
                    "I could not find relevant information "
                    "in your uploaded documents to answer "
                    "this question."
                ),
                "sources": [],
            }

        # Step 3: Expand context with neighbouring chunks.
        expanded_chunks = await self.retrieval_service.expand_context(
            retrieved_chunks=retrieved_chunks,
            window_size=1,
            max_chunks=15,
        )

        # Step 4: Generate answer using expanded context.
        answer = await self.llm_service.generate_answer(
            question=question,
            context=expanded_chunks,
        )

        # Step 5: Build source metadata using the EXACT
        # same context and order supplied to the LLM.
        sources = []

        for index, chunk in enumerate(expanded_chunks, start=1):
            sources.append({
                "source_number": index,
                "chunk_id": chunk["chunk_id"],
                "document_id": chunk["document_id"],
                "page_number": chunk["page_number"],
                "chunk_index": chunk["chunk_index"],
                "similarity_score": chunk["similarity_score"],
                "is_semantic_match": chunk["is_semantic_match"],
            })

        return {
            "answer": answer,
            "sources": sources,
        }
