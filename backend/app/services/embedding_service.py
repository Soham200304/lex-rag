from functools import lru_cache

from sentence_transformers import SentenceTransformer


MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
EMBEDDING_DIMENSIONS = 384


@lru_cache(maxsize=1)
def _load_model() -> SentenceTransformer:
    """Load the embedding model once per Python process."""
    return SentenceTransformer(
        MODEL_NAME,
        device="cpu",
    )


class EmbeddingService:
    """Generate normalized embeddings for document text."""

    def embed_texts(
        self,
        texts: list[str],
    ) -> list[list[float]]:
        if not texts:
            return []

        cleaned_texts = [
            text.strip() for text in texts
        ]

        if any(not text for text in cleaned_texts):
            raise ValueError(
                "Cannot generate embeddings for empty text."
            )

        model = _load_model()

        vectors = model.encode(
            cleaned_texts,
            batch_size=32,
            show_progress_bar=False,
            convert_to_numpy=True,
            normalize_embeddings=True,
        )

        if vectors.shape != (
            len(cleaned_texts),
            EMBEDDING_DIMENSIONS,
        ):
            raise ValueError(
                f"Unexpected embedding shape: {vectors.shape}"
            )

        return vectors.tolist()

    def embed_text(self, text: str) -> list[float]:
        """Generate an embedding for a single text."""
        return self.embed_texts([text])[0]