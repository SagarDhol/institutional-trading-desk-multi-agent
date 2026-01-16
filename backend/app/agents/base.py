"""
Base Agent Class

Provides the foundation for all trading analysis agents with:
- Common interface
- RAG integration
- LLM invocation
- Output parsing
"""

from abc import ABC, abstractmethod
from typing import Any, Generic, TypeVar

import structlog
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel

from app.models.router import TaskComplexity, get_model_router
from app.rag.reranker import get_compressor, get_reranker
from app.rag.retriever import get_retriever
from app.rag.verifier import get_verifier
from app.schemas.state import TradingState
from app.utils.exceptions import AgentExecutionError

logger = structlog.get_logger(__name__)

T = TypeVar("T", bound=BaseModel)


class BaseAgent(ABC, Generic[T]):
    """
    Abstract base class for all trading analysis agents.
    
    Provides common functionality:
    - RAG-based context retrieval
    - LLM invocation with structured output
    - Error handling and logging
    """
    
    def __init__(self) -> None:
        self._router = get_model_router()
        self._retriever = get_retriever()
        self._reranker = get_reranker()
        self._compressor = get_compressor()
        self._verifier = get_verifier()
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Agent identifier for logging."""
        ...
    
    @property
    @abstractmethod
    def system_prompt(self) -> str:
        """System prompt for the agent."""
        ...
    
    @property
    @abstractmethod
    def output_schema(self) -> type[T]:
        """Pydantic schema for structured output."""
        ...
    
    @property
    def complexity(self) -> TaskComplexity:
        """Task complexity for model routing."""
        return TaskComplexity.MEDIUM
    
    @property
    def document_types(self) -> list[str] | None:
        """Document types to retrieve. None for all."""
        return None
    
    async def analyze(self, state: TradingState) -> T:
        """
        Main entry point for agent analysis.
        
        Args:
            state: Current trading workflow state
            
        Returns:
            Structured analysis output
            
        Raises:
            AgentExecutionError: If analysis fails
        """
        symbol = state["stock_symbol"]
        
        logger.info(
            f"Starting {self.name} analysis",
            symbol=symbol,
            thread_id=state["thread_id"],
        )
        
        try:
            # 1. Retrieve relevant context
            context = await self._get_context(symbol)
            
            # 2. Build prompt
            prompt = self._build_prompt(state, context)
            
            # 3. Invoke LLM
            result = await self._invoke_llm(prompt)
            
            # 4. Verify output (optional)
            if context:
                await self._verify_output(result, context)
            
            logger.info(
                f"{self.name} analysis complete",
                symbol=symbol,
            )
            
            return result
            
        except Exception as e:
            logger.exception(f"{self.name} analysis failed", symbol=symbol)
            raise AgentExecutionError(
                f"{self.name} failed: {e}",
                details={"agent": self.name, "symbol": symbol},
            ) from e
    
    async def _get_context(self, symbol: str) -> list[dict[str, Any]]:
        """Retrieve and process context documents. Gracefully degrades if RAG fails."""
        try:
            # Build query based on agent type
            query = self._build_retrieval_query(symbol)
            
            # Retrieve documents
            docs = await self._retriever.retrieve(
                query=query,
                symbol=symbol,
                document_types=self.document_types,
            )
            
            if not docs:
                logger.warning(f"No documents found for {self.name}", symbol=symbol)
                return []
            
            # Rerank for relevance
            reranked = await self._reranker.rerank(query, docs)
            
            return reranked
        except Exception as e:
            # Gracefully degrade - continue without RAG context
            logger.warning(
                f"RAG retrieval failed for {self.name}, proceeding without context",
                symbol=symbol,
                error=str(e),
            )
            return []
    
    def _build_retrieval_query(self, symbol: str) -> str:
        """Build retrieval query for context."""
        return f"Latest information about {symbol} for {self.name.lower()} analysis"
    
    @abstractmethod
    def _build_prompt(self, state: TradingState, context: list[dict[str, Any]]) -> str:
        """Build the analysis prompt."""
        ...
    
    async def _invoke_llm(self, prompt: str) -> T:
        """Invoke LLM with structured output."""
        messages = [
            SystemMessage(content=self.system_prompt),
            HumanMessage(content=prompt),
        ]
        
        try:
            result, provider = await self._router.invoke_with_structured_output(
                messages,
                output_schema=self.output_schema,
                complexity=self.complexity,
            )
            
            logger.debug(f"LLM response from {provider}")
            return result
            
        except Exception as e:
            # Fallback: try without structured output
            logger.warning(f"Structured output failed, trying text: {e}")
            response, provider = await self._router.invoke(
                messages,
                complexity=self.complexity,
            )
            
            # Parse manually
            return self._parse_response(response.content)
    
    def _parse_response(self, response: str) -> T:
        """Parse text response into structured output."""
        # Default implementation - subclasses can override
        raise NotImplementedError("Manual parsing not implemented")
    
    async def _verify_output(
        self,
        output: T,
        sources: list[dict[str, Any]],
    ) -> None:
        """Verify output against sources."""
        try:
            result = await self._verifier.verify_agent_output(
                agent_name=self.name,
                output=output.model_dump(),
                sources=sources,
            )
            
            if not result["verified"]:
                logger.warning(
                    f"{self.name} output verification issues",
                    supported_ratio=result["supported_ratio"],
                )
        except Exception as e:
            # Don't fail on verification errors
            logger.warning(f"Verification skipped: {e}")
    
    def _format_context(self, context: list[dict[str, Any]]) -> str:
        """Format context documents for prompt."""
        return self._compressor.compress(context, "")
