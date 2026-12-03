from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.dependencies.auth import get_current_user
from app.models.document import DocumentStatus
from app.models.user import User
from app.repositories.chunk_repository import ChunkRepository
from app.repositories.document_repository import DocumentRepository
from app.schemas.search import SearchRequest, SearchResponse
from app.services.embedding_service import EmbeddingService
from app.services.retrieval_service import RetrievalService


router = APIRouter(
    prefix="/search",
    tags=["Semantic Search"],
)


@router.post(
    "",
    response_model=SearchResponse,
)
async def search_documents(
    request: SearchRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # Validate ownership and processing status when
    # the user wants to search a specific document.
    if request.document_id is not None:
        document_repository = DocumentRepository(db)

        document = await document_repository.get_by_id(
            document_id=request.document_id,
            owner_id=current_user.id,
        )

        if document is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found.",
            )

        if document.status != DocumentStatus.PROCESSED:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Document has not been processed yet.",
            )

    chunk_repository = ChunkRepository(db)

    retrieval_service = RetrievalService(
        chunk_repository=chunk_repository,
        embedding_service=EmbeddingService(),
    )

    results = await retrieval_service.search(
        query=request.query.strip(),
        owner_id=current_user.id,
        limit=request.limit,
        document_id=request.document_id,
    )

    return SearchResponse(
        query=request.query.strip(),
        total=len(results),
        results=results,
    )