
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.dependencies.auth import get_current_user
from app.models.document import DocumentStatus
from app.models.user import User
from app.repositories.chunk_repository import ChunkRepository
from app.repositories.document_repository import DocumentRepository
from app.schemas.qa import QARequest, QAResponse
from app.services.embedding_service import EmbeddingServicecls
from app.services.llm_service import LLMService, LLMServiceError
from app.services.qa_service import QAService


router = APIRouter(
    prefix="/qa",
    tags=["Legal Question Answering"],
)


@router.post(
    "/ask",
    response_model=QAResponse,
)
async def ask_question(
    request: QARequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):

    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Question cannot be empty.",
        )

    # Validate document ownership and processing status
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

    try:
        qa_service = QAService(
            chunk_repository=ChunkRepository(db),
            embedding_service=EmbeddingService(),
            llm_service=LLMService(),
        )

        result = await qa_service.ask(
            question=question,
            owner_id=current_user.id,
            limit=request.limit,
            document_id=request.document_id,
        )

        return QAResponse(
            question=question,
            answer=result["answer"],
            total_sources=len(result["sources"]),
            sources=result["sources"],
        )

    except LLMServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
