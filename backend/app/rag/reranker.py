"""
Document Reranking

Implements reranking of retrieved documents using:
- LLM-based relevance scoring
- Cross-document deduplication
- Context compression
"""

from typing import Any

import structlog
from langchain_core.messages import HumanMessage, SystemMessage

from app.config import get_settings
from app.models.router import TaskComplexity, get_model_router
from app.utils.exceptions import RerankingError

logger = structlog.get_logger(__name__)


RERANK_SYSTEM_PROMPT = """You are a financial document relevance scorer. Given a query and a document, 
rate the document's relevance on a scale of 0.0 to 1.0.

Scoring criteria:
- 1.0: Directly answers the query with specific, actionable information
- 0.8: Highly relevant with useful context
- 0.6: Moderately relevant, provides background
- 0.4: Tangentially related
- 0.2: Barely relevant
- 0.0: Not relevant

Respond with ONLY a number between 0.0 and 1.0."""


class LLMReranker:
    """
    LLM-based document reranker.
    
    Uses LLM to score document relevance for more accurate ranking
    than pure embedding similarity.
    """
    
    def __init__(self) -> None:
        self._settings = get_settings()
        self._router = get_model_router()
    
    async def rerank(
        self,
        query: str,
        documents: list[dict[str, Any]],
        top_k: int | None = None,
    ) -> list[dict[str, Any]]:
        """
        Rerank documents using LLM relevance scoring.
        
        Args:
            query: Original search query
            documents: Retrieved documents with text
            top_k: Number of top documents to return
            
        Returns:
            Reranked and filtered documents
        """
        top_k = top_k or self._settings.rag.rerank_top_k
        
        if not documents:
            return []
        
        if len(documents) <= top_k:
            # No need to rerank if we have fewer docs than requested
            return documents
        
        logger.debug(
            "Reranking documents",
            query_length=len(query),
            num_documents=len(documents),
            target_top_k=top_k,
        )
        
        try:
            # Score each document
            scored_docs = []
            for doc in documents:
                text = doc.get("metadata", {}).get("text", "")
                if not text:
                    continue
                
                score = await self._score_document(query, text)
                scored_docs.append({
                    **doc,
                    "rerank_score": score,
                })
            
            # Sort by rerank score and take top_k
            scored_docs.sort(key=lambda x: x["rerank_score"], reverse=True)
            top_docs = scored_docs[:top_k]
            
            logger.debug(
                "Reranking complete",
                original_count=len(documents),
                reranked_count=len(top_docs),
                top_score=top_docs[0]["rerank_score"] if top_docs else 0,
            )
            
            return top_docs
            
        except Exception as e:
            logger.exception("Reranking failed")
            raise RerankingError(f"Failed to rerank documents: {e}") from e
    
    async def _score_document(self, query: str, document: str) -> float:
        """Score a single document against the query."""
        # Truncate document if too long
        max_doc_length = 2000
        if len(document) > max_doc_length:
            document = document[:max_doc_length] + "..."
        
        messages = [
            SystemMessage(content=RERANK_SYSTEM_PROMPT),
            HumanMessage(content=f"Query: {query}\n\nDocument: {document}"),
        ]
        
        try:
            response, _ = await self._router.invoke(
                messages,
                complexity=TaskComplexity.SIMPLE,
                temperature=0,
                max_tokens=10,
            )
            
            # Parse score from response
            score_text = response.content.strip()
            score = float(score_text)
            return max(0.0, min(1.0, score))  # Clamp to [0, 1]
            
        except (ValueError, AttributeError):
            logger.warning("Failed to parse rerank score, using default")
            return 0.5


class ContextCompressor:
    """
    Compress and deduplicate retrieved context.
    
    Reduces redundancy and extracts most relevant portions
    to fit within LLM context limits.
    """
    
    def __init__(self, max_context_length: int = 8000) -> None:
        self.max_context_length = max_context_length
    
    def compress(
        self,
        documents: list[dict[str, Any]],
        query: str,
    ) -> str:
        """
        Compress documents into a single context string.
        
        Args:
            documents: Reranked documents
            query: Original query for relevance
            
        Returns:
            Compressed context string
        """
        if not documents:
            return ""
        
        # Deduplicate by content similarity
        unique_docs = self._deduplicate(documents)
        
        # Build context with source attribution
        context_parts = []
        total_length = 0
        
        for i, doc in enumerate(unique_docs):
            text = doc.get("metadata", {}).get("text", "")
            source = doc.get("metadata", {}).get("source", "unknown")
            doc_type = doc.get("metadata", {}).get("document_type", "")
            
            # Format with source
            formatted = f"[Source {i+1}: {doc_type} from {source}]\n{text}\n"
            
            if total_length + len(formatted) > self.max_context_length:
                # Truncate last document if needed
                remaining = self.max_context_length - total_length - 50
                if remaining > 100:
                    formatted = formatted[:remaining] + "...\n"
                    context_parts.append(formatted)
                break
            
            context_parts.append(formatted)
            total_length += len(formatted)
        
        return "\n".join(context_parts)
    
    def _deduplicate(
        self,
        documents: list[dict[str, Any]],
        similarity_threshold: float = 0.8,
    ) -> list[dict[str, Any]]:
        """Remove near-duplicate documents."""
        if len(documents) <= 1:
            return documents
        
        unique = [documents[0]]
        
        for doc in documents[1:]:
            text = doc.get("metadata", {}).get("text", "")
            
            is_duplicate = False
            for unique_doc in unique:
                unique_text = unique_doc.get("metadata", {}).get("text", "")
                
                # Simple similarity check based on shared words
                if self._text_similarity(text, unique_text) > similarity_threshold:
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                unique.append(doc)
        
        return unique
    
    def _text_similarity(self, text1: str, text2: str) -> float:
        """Calculate simple text similarity."""
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())
        
        if not words1 or not words2:
            return 0.0
        
        intersection = words1 & words2
        union = words1 | words2
        
        return len(intersection) / len(union)


# Singletons
_reranker: LLMReranker | None = None
_compressor: ContextCompressor | None = None


def get_reranker() -> LLMReranker:
    """Get singleton reranker."""
    global _reranker
    if _reranker is None:
        _reranker = LLMReranker()
    return _reranker


def get_compressor() -> ContextCompressor:
    """Get singleton compressor."""
    global _compressor
    if _compressor is None:
        _compressor = ContextCompressor()
    return _compressor
