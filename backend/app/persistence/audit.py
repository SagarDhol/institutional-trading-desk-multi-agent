"""
Audit Trail Implementation

Logs all trading decisions and workflow events for:
- Compliance and regulatory requirements
- Debugging and analysis
- Performance tracking
"""

from datetime import UTC, datetime
from typing import Any

import structlog

from app.graph.state import GraphState
from app.schemas.state import AgentOutputs, TradeRecommendation

logger = structlog.get_logger(__name__)


class AuditTrail:
    """
    Audit trail for trading decisions.
    
    Logs all significant events in the trading workflow
    for compliance and debugging purposes.
    """
    
    def __init__(self) -> None:
        self._logger = structlog.get_logger("audit")
    
    def log_workflow_started(
        self,
        thread_id: str,
        symbol: str,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """Log workflow initiation."""
        self._logger.info(
            "WORKFLOW_STARTED",
            event_type="workflow_started",
            thread_id=thread_id,
            symbol=symbol,
            metadata=metadata or {},
            timestamp=datetime.now(UTC).isoformat(),
        )
    
    def log_agent_completed(
        self,
        thread_id: str,
        agent_name: str,
        success: bool,
        duration_ms: float | None = None,
        error: str | None = None,
    ) -> None:
        """Log agent execution completion."""
        self._logger.info(
            "AGENT_COMPLETED",
            event_type="agent_completed",
            thread_id=thread_id,
            agent_name=agent_name,
            success=success,
            duration_ms=duration_ms,
            error=error,
            timestamp=datetime.now(UTC).isoformat(),
        )
    
    def log_recommendation_generated(
        self,
        thread_id: str,
        recommendation: TradeRecommendation,
    ) -> None:
        """Log final trade recommendation."""
        self._logger.info(
            "RECOMMENDATION_GENERATED",
            event_type="recommendation_generated",
            thread_id=thread_id,
            symbol=recommendation.symbol,
            action=recommendation.action.value,
            confidence=recommendation.confidence,
            entry_price=recommendation.entry_price,
            target_price=recommendation.target_price,
            stop_loss=recommendation.stop_loss,
            position_size=recommendation.position_size,
            timestamp=datetime.now(UTC).isoformat(),
        )
    
    def log_approval_requested(
        self,
        thread_id: str,
        symbol: str,
        recommendation_action: str,
    ) -> None:
        """Log approval request."""
        self._logger.info(
            "APPROVAL_REQUESTED",
            event_type="approval_requested",
            thread_id=thread_id,
            symbol=symbol,
            recommendation_action=recommendation_action,
            timestamp=datetime.now(UTC).isoformat(),
        )
    
    def log_approval_decision(
        self,
        thread_id: str,
        decision: str,
        approved_by: str,
        notes: str | None = None,
    ) -> None:
        """Log human approval decision."""
        self._logger.info(
            "APPROVAL_DECISION",
            event_type="approval_decision",
            thread_id=thread_id,
            decision=decision,
            approved_by=approved_by,
            notes=notes,
            timestamp=datetime.now(UTC).isoformat(),
        )
    
    def log_workflow_completed(
        self,
        thread_id: str,
        symbol: str,
        final_status: str,
        total_duration_ms: float | None = None,
    ) -> None:
        """Log workflow completion."""
        self._logger.info(
            "WORKFLOW_COMPLETED",
            event_type="workflow_completed",
            thread_id=thread_id,
            symbol=symbol,
            final_status=final_status,
            total_duration_ms=total_duration_ms,
            timestamp=datetime.now(UTC).isoformat(),
        )
    
    def log_workflow_halted(
        self,
        thread_id: str,
        symbol: str,
        reason: str,
    ) -> None:
        """Log workflow halt."""
        self._logger.warning(
            "WORKFLOW_HALTED",
            event_type="workflow_halted",
            thread_id=thread_id,
            symbol=symbol,
            reason=reason,
            timestamp=datetime.now(UTC).isoformat(),
        )
    
    def log_retry_attempt(
        self,
        thread_id: str,
        retry_count: int,
        reason: str,
    ) -> None:
        """Log retry attempt."""
        self._logger.info(
            "RETRY_ATTEMPT",
            event_type="retry_attempt",
            thread_id=thread_id,
            retry_count=retry_count,
            reason=reason,
            timestamp=datetime.now(UTC).isoformat(),
        )
    
    def log_risk_block(
        self,
        thread_id: str,
        symbol: str,
        risk_score: float,
        risk_factors: list[str],
    ) -> None:
        """Log trade blocked by risk management."""
        self._logger.warning(
            "RISK_BLOCK",
            event_type="risk_block",
            thread_id=thread_id,
            symbol=symbol,
            risk_score=risk_score,
            risk_factors=risk_factors,
            timestamp=datetime.now(UTC).isoformat(),
        )


# Singleton
_audit_trail: AuditTrail | None = None


def get_audit_trail() -> AuditTrail:
    """Get singleton audit trail."""
    global _audit_trail
    if _audit_trail is None:
        _audit_trail = AuditTrail()
    return _audit_trail
