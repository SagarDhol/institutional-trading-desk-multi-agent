"""
Document Ingestion Pipeline

Handles end-to-end document ingestion:
1. Document loading
2. Chunking
3. Embedding generation
4. Vector storage in Pinecone
"""

from datetime import UTC, datetime
from typing import Any

import structlog
from pinecone import Pinecone, ServerlessSpec

from app.config import get_settings
from app.rag.chunking import get_chunker
from app.rag.embeddings import get_embedding_service
from app.utils.exceptions import DocumentIngestionError
from app.utils.retry import with_retry

logger = structlog.get_logger(__name__)


class PineconeClient:
    """
    Pinecone vector database client.
    
    Handles index management and vector operations.
    """
    
    def __init__(self) -> None:
        self._settings = get_settings()
        self._client: Pinecone | None = None
        self._index = None
    
    @property
    def client(self) -> Pinecone:
        """Get or create Pinecone client."""
        if self._client is None:
            if not self._settings.has_pinecone_key():
                raise DocumentIngestionError("Pinecone API key not configured")
            
            self._client = Pinecone(
                api_key=self._settings.pinecone.api_key.get_secret_value()
            )
        return self._client
    
    def get_or_create_index(self, dimension: int = 1536):
        """
        Get or create the Pinecone index.
        
        Args:
            dimension: Embedding dimension (1536 for OpenAI)
            
        Returns:
            Pinecone index instance
        """
        index_name = self._settings.pinecone.index_name
        
        # Check if index exists
        existing_indexes = [idx.name for idx in self.client.list_indexes()]
        
        if index_name not in existing_indexes:
            logger.info(f"Creating Pinecone index: {index_name}")
            
            self.client.create_index(
                name=index_name,
                dimension=dimension,
                metric="cosine",
                spec=ServerlessSpec(
                    cloud="aws",
                    region=self._settings.pinecone.environment,
                ),
            )
        
        self._index = self.client.Index(index_name)
        return self._index
    
    @property
    def index(self):
        """Get the index (creating if needed)."""
        if self._index is None:
            self._index = self.get_or_create_index()
        return self._index
    
    @with_retry(exceptions=(Exception,))
    async def upsert_vectors(
        self,
        vectors: list[dict[str, Any]],
        namespace: str = "",
    ) -> int:
        """
        Upsert vectors to Pinecone.
        
        Args:
            vectors: List of vector dicts with id, values, metadata
            namespace: Optional namespace
            
        Returns:
            Number of vectors upserted
        """
        if not vectors:
            return 0
        
        # Pinecone upsert format
        upsert_data = [
            {
                "id": v["id"],
                "values": v["values"],
                "metadata": v.get("metadata", {}),
            }
            for v in vectors
        ]
        
        # Batch upsert (Pinecone recommends 100 vectors per batch)
        batch_size = 100
        total_upserted = 0
        
        for i in range(0, len(upsert_data), batch_size):
            batch = upsert_data[i : i + batch_size]
            self.index.upsert(vectors=batch, namespace=namespace)
            total_upserted += len(batch)
            
            logger.debug(
                "Upserted batch",
                batch_num=i // batch_size + 1,
                batch_size=len(batch),
                total=total_upserted,
            )
        
        return total_upserted
    
    @with_retry(exceptions=(Exception,))
    async def query(
        self,
        query_vector: list[float],
        top_k: int = 10,
        namespace: str = "",
        filter: dict[str, Any] | None = None,
        include_metadata: bool = True,
    ) -> list[dict[str, Any]]:
        """
        Query Pinecone for similar vectors.
        
        Args:
            query_vector: Query embedding
            top_k: Number of results
            namespace: Optional namespace
            filter: Optional metadata filter
            include_metadata: Include metadata in results
            
        Returns:
            List of matches with id, score, metadata
        """
        results = self.index.query(
            vector=query_vector,
            top_k=top_k,
            namespace=namespace,
            filter=filter,
            include_metadata=include_metadata,
        )
        
        return [
            {
                "id": match.id,
                "score": match.score,
                "metadata": match.metadata or {},
            }
            for match in results.matches
        ]


# Singleton
_pinecone_client: PineconeClient | None = None


def get_pinecone_client() -> PineconeClient:
    """Get singleton Pinecone client."""
    global _pinecone_client
    if _pinecone_client is None:
        _pinecone_client = PineconeClient()
    return _pinecone_client


async def ingest_text(
    document_id: str,
    content: str,
    document_type: str,
    symbol: str | None = None,
    source: str = "unknown",
    metadata: dict[str, Any] | None = None,
) -> int:
    """
    Ingest text document into the RAG pipeline.
    
    Args:
        document_id: Unique document identifier
        content: Document text content
        document_type: Type (earnings, 10k, news, etc.)
        symbol: Associated stock symbol
        source: Document source
        metadata: Additional metadata
        
    Returns:
        Number of chunks created
    """
    logger.info(
        "Starting document ingestion",
        document_id=document_id,
        document_type=document_type,
        symbol=symbol,
        content_length=len(content),
    )
    
    try:
        # 1. Chunk the document
        chunker = get_chunker(document_type)
        base_metadata = {
            "document_id": document_id,
            "document_type": document_type,
            "symbol": symbol.upper() if symbol else None,
            "source": source,
            "ingested_at": datetime.now(UTC).isoformat(),
            **(metadata or {}),
        }
        
        chunks = chunker.chunk_text(content, base_metadata)
        
        if not chunks:
            logger.warning("No chunks created from document", document_id=document_id)
            return 0
        
        logger.debug(f"Created {len(chunks)} chunks")
        
        # 2. Generate embeddings
        embedding_service = get_embedding_service()
        chunks = await embedding_service.embed_chunks(chunks)
        
        # 3. Prepare vectors for Pinecone
        vectors = [
            {
                "id": f"{document_id}_{i}",
                "values": chunk["embedding"],
                "metadata": {
                    **chunk["metadata"],
                    "text": chunk["text"][:1000],  # Store truncated text for context
                },
            }
            for i, chunk in enumerate(chunks)
        ]
        
        # 4. Upsert to Pinecone
        pinecone = get_pinecone_client()
        namespace = symbol.upper() if symbol else "general"
        await pinecone.upsert_vectors(vectors, namespace=namespace)
        
        logger.info(
            "Document ingestion complete",
            document_id=document_id,
            chunks_created=len(chunks),
            namespace=namespace,
        )
        
        return len(chunks)
        
    except Exception as e:
        logger.exception("Document ingestion failed", document_id=document_id)
        raise DocumentIngestionError(
            f"Failed to ingest document: {e}",
            details={"document_id": document_id},
        ) from e
