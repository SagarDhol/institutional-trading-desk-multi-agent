"""
Embedding Service

Provides embedding generation using:
- FastEmbed for local, high-performance embeddings
- Batch processing for efficiency
"""

import sys
from typing import Any

import structlog
from fastembed import TextEmbedding

from app.config import get_settings
from app.utils.exceptions import EmbeddingError
from app.utils.retry import with_retry

logger = structlog.get_logger(__name__)


class EmbeddingService:
    """
    Embedding generation service.

    Uses FastEmbed for local, CPU-optimized embedding generation.
    Supports BAAI/bge-small-en-v1.5 and other models.
    """

    def __init__(self) -> None:
        self._settings = get_settings()
        self._model: TextEmbedding | None = None

    @property
    def model(self) -> TextEmbedding:
        """Lazy initialization of FastEmbed model."""
        if self._model is None:
            try:
                logger.info(
                    "Initializing FastEmbed model",
                    model_name=self._settings.llm.embedding_model,
                )
                self._model = TextEmbedding(model_name=self._settings.llm.embedding_model)
            except Exception as e:
                logger.exception("Failed to initialize FastEmbed model")
                raise EmbeddingError(f"FastEmbed initialization failed: {e}") from e
        return self._model

    @with_retry(exceptions=(Exception,))
    async def embed_text(self, text: str) -> list[float]:
        """
        Generate embedding for a single text.

        Args:
            text: Text to embed

        Returns:
            Embedding vector
        """
        try:
            # FastEmbed returns a generator of numpy arrays
            embeddings = list(self.model.embed([text]))
            return embeddings[0].tolist()
        except Exception as e:
            logger.exception("Embedding generation failed", error=str(e))
            raise EmbeddingError(f"Failed to generate embedding: {e}") from e

    @with_retry(exceptions=(Exception,))
    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """
        Generate embeddings for multiple texts.

        Args:
            texts: List of texts to embed

        Returns:
            List of embedding vectors
        """
        if not texts:
            return []

        try:
            embeddings = list(self.model.embed(texts))
            return [e.tolist() for e in embeddings]
        except Exception as e:
            logger.exception("Batch embedding failed", count=len(texts))
            raise EmbeddingError(f"Failed to generate embeddings: {e}") from e

    async def embed_documents(
        self,
        documents: list[Any],
        text_key: str = "page_content",
    ) -> list[tuple[Any, list[float]]]:
        """
        Embed a list of LangChain documents.

        Args:
            documents: List of documents with text content
            text_key: Key to extract text from documents

        Returns:
            List of (document, embedding) tuples
        """
        if not documents:
            return []

        texts = [
            getattr(doc, text_key, doc.page_content)
            for doc in documents
        ]

        embeddings = await self.embed_texts(texts)

        return list(zip(documents, embeddings))


# Singleton
_embedding_service: EmbeddingService | None = None


def get_embedding_service() -> EmbeddingService:
    """Get singleton embedding service."""
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService()
    return _embedding_service
