"""
Custom Exceptions

Centralized exception definitions for the Trading Desk application.
Provides specific error types for different failure modes to enable
proper error handling and recovery.
"""

from typing import Any


class TradingDeskError(Exception):
    """Base exception for all Trading Desk errors."""

    def __init__(self, message: str, details: dict[str, Any] | None = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}


# =============================================================================
# LLM Errors
# =============================================================================


class LLMError(TradingDeskError):
    """Base exception for LLM-related errors."""


class LLMProviderUnavailableError(LLMError):
    """Raised when an LLM provider is unavailable or not configured."""


class LLMTimeoutError(LLMError):
    """Raised when an LLM call times out."""


class LLMRateLimitError(LLMError):
    """Raised when rate limited by an LLM provider."""


class LLMResponseParseError(LLMError):
    """Raised when unable to parse LLM response."""


class LLMInvocationError(LLMError):
    """Raised when an LLM invocation fails."""


# =============================================================================
# RAG Errors
# =============================================================================


class RAGError(TradingDeskError):
    """Base exception for RAG pipeline errors."""


class DocumentIngestionError(RAGError):
    """Raised when document ingestion fails."""


class EmbeddingError(RAGError):
    """Raised when embedding generation fails."""


class RetrievalError(RAGError):
    """Raised when document retrieval fails."""


class RerankingError(RAGError):
    """Raised when reranking fails."""


class HallucinationDetectedError(RAGError):
    """Raised when hallucination is detected in LLM output."""


# =============================================================================
# Agent Errors
# =============================================================================


class AgentError(TradingDeskError):
    """Base exception for agent-related errors."""


class AgentTimeoutError(AgentError):
    """Raised when an agent execution times out."""


class AgentExecutionError(AgentError):
    """Raised when an agent fails during execution."""


class LowConfidenceError(AgentError):
    """Raised when agent confidence is below threshold."""


# =============================================================================
# Workflow Errors
# =============================================================================


class WorkflowError(TradingDeskError):
    """Base exception for workflow/graph errors."""


class WorkflowNotFoundError(WorkflowError):
    """Raised when a workflow/thread is not found."""


class WorkflowStateError(WorkflowError):
    """Raised when workflow state is invalid."""


class CheckpointError(WorkflowError):
    """Raised when checkpoint operations fail."""


class ApprovalRequiredError(WorkflowError):
    """Raised when human approval is required to continue."""

    def __init__(self, thread_id: str, recommendation: dict[str, Any]):
        super().__init__(
            f"Human approval required for thread {thread_id}",
            details={"thread_id": thread_id, "recommendation": recommendation},
        )
        self.thread_id = thread_id
        self.recommendation = recommendation


# =============================================================================
# Risk Errors
# =============================================================================


class RiskError(TradingDeskError):
    """Base exception for risk-related errors."""


class HighRiskError(RiskError):
    """Raised when risk assessment indicates high risk."""

    def __init__(self, risk_score: float, risk_factors: list[str]):
        super().__init__(
            f"High risk detected: {risk_score:.2%}",
            details={"risk_score": risk_score, "risk_factors": risk_factors},
        )
        self.risk_score = risk_score
        self.risk_factors = risk_factors


class TradeBlockedError(RiskError):
    """Raised when a trade is blocked by risk management."""


# =============================================================================
# API Errors
# =============================================================================


class APIError(TradingDeskError):
    """Base exception for API-related errors."""


class ValidationError(APIError):
    """Raised for request validation errors."""


class ResourceNotFoundError(APIError):
    """Raised when a requested resource is not found."""
