"""
Hybrid Retriever

Implements advanced retrieval with:
- Semantic search via Pinecone
- Metadata filtering
- Contextual retrieval
"""

from typing import Any

import structlog

from app.config import get_settings
from app.rag.embeddings import get_embedding_service
from app.rag.ingestion import get_pinecone_client
from app.utils.exceptions import RetrievalError
from app.utils.retry import with_retry

logger = structlog.get_logger(__name__)


class HybridRetriever:
    """
    Hybrid retrieval combining semantic and metadata-based search.
    
    Features:
    - Semantic similarity via embeddings
    - Metadata filters for document type, symbol, date
    - Score thresholding
    """
    
    def __init__(self) -> None:
        self._settings = get_settings()
        self._embedding_service = get_embedding_service()
        self._pinecone = get_pinecone_client()
    
    @with_retry(exceptions=(Exception,))
    async def retrieve(
        self,
        query: str,
        symbol: str | None = None,
        document_types: list[str] | None = None,
        top_k: int | None = None,
        min_score: float | None = None,
    ) -> list[dict[str, Any]]:
        """
        Retrieve relevant documents.
        
        Args:
            query: Search query
            symbol: Filter by stock symbol
            document_types: Filter by document types
            top_k: Number of results (default from settings)
            min_score: Minimum relevance score (default from settings)
            
        Returns:
            List of relevant documents with text and metadata
        """
        top_k = top_k or self._settings.rag.top_k_results
        min_score = min_score or self._settings.rag.min_relevance_score
        
        logger.debug(
            "Retrieving documents",
            query_length=len(query),
            symbol=symbol,
            document_types=document_types,
            top_k=top_k,
        )
        
        try:
            # 1. Generate query embedding
            query_embedding = await self._embedding_service.embed_text(query)
            
            # 2. Build metadata filter
            metadata_filter = self._build_filter(symbol, document_types)
            
            # 3. Query Pinecone
            namespace = symbol.upper() if symbol else ""
            results = await self._pinecone.query(
                query_vector=query_embedding,
                top_k=top_k,
                namespace=namespace,
                filter=metadata_filter,
                include_metadata=True,
            )
            
            # 4. Filter by score
            filtered_results = [
                r for r in results
                if r["score"] >= min_score
            ]
            
            logger.debug(
                "Retrieved documents",
                total_results=len(results),
                filtered_results=len(filtered_results),
            )
            
            return filtered_results
            
        except Exception as e:
            logger.exception("Retrieval failed", query=query[:100])
            raise RetrievalError(f"Failed to retrieve documents: {e}") from e
    
    def _build_filter(
        self,
        symbol: str | None,
        document_types: list[str] | None,
    ) -> dict[str, Any] | None:
        """Build Pinecone metadata filter."""
        conditions = []
        
        if symbol:
            conditions.append({"symbol": {"$eq": symbol.upper()}})
        
        if document_types:
            conditions.append({"document_type": {"$in": document_types}})
        
        if not conditions:
            return None
        
        if len(conditions) == 1:
            return conditions[0]
        
        return {"$and": conditions}
    
    async def retrieve_for_agent(
        self,
        query: str,
        agent_type: str,
        symbol: str,
    ) -> list[dict[str, Any]]:
        """
        Retrieve documents tailored for a specific agent type.
        
        Args:
            query: Search query
            agent_type: Type of agent (news, fundamental, technical, sentiment)
            symbol: Stock symbol
            
        Returns:
            Filtered documents appropriate for the agent
        """
        # Agent-specific document type mapping
        agent_doc_types = {
            "news": ["news", "market_update", "press_release"],
            "fundamental": ["10k", "10q", "earnings", "financial_statement"],
            "technical": ["market_data", "price_analysis"],
            "sentiment": ["news", "social", "analyst_report"],
        }
        
        doc_types = agent_doc_types.get(agent_type)
        
        return await self.retrieve(
            query=query,
            symbol=symbol,
            document_types=doc_types,
        )


# Singleton
_retriever: HybridRetriever | None = None


def get_retriever() -> HybridRetriever:
    """Get singleton retriever."""
    global _retriever
    if _retriever is None:
        _retriever = HybridRetriever()
    return _retriever
