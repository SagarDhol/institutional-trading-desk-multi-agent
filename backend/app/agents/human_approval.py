"""
Human Approval Agent

Handles human-in-the-loop approval workflow:
- Presents recommendation for review
- Processes approval/rejection/modification
- Updates workflow state based on decision
"""

import structlog

from app.schemas.state import (
    ApprovalStatus,
    TradeAction,
    TradeRecommendation,
    TradingState,
    WorkflowStatus,
)

logger = structlog.get_logger(__name__)


class HumanApprovalAgent:
    """
    Agent for human-in-the-loop approval.
    
    This agent runs when the workflow reaches the approval stage.
    It prepares the recommendation for human review and processes
    the human's decision.
    """
    
    @property
    def name(self) -> str:
        return "HumanApprovalAgent"
    
    def prepare_for_approval(self, state: TradingState) -> dict:
        """
        Prepare recommendation summary for human review.
        
        Args:
            state: Current workflow state
            
        Returns:
            Summary dictionary for human review
        """
        agent_outputs = state.get("agent_outputs")
        recommendation = agent_outputs.recommendation if agent_outputs else None
        
        if not recommendation:
            return {
                "error": "No recommendation available for approval",
                "symbol": state["stock_symbol"],
            }
        
        # Calculate consensus score from agent confidences
        confidences = []
        if agent_outputs:
            if agent_outputs.news:
                confidences.append(agent_outputs.news.confidence.score)
            if agent_outputs.fundamental:
                confidences.append(agent_outputs.fundamental.confidence.score)
            if agent_outputs.technical:
                confidences.append(agent_outputs.technical.confidence.score)
            if agent_outputs.sentiment:
                confidences.append(agent_outputs.sentiment.confidence.score)
        
        avg_confidence = sum(confidences) / len(confidences) if confidences else 0.5
        
        summary = {
            "symbol": state["stock_symbol"],
            "action": recommendation.action.value,
            "confidence": recommendation.confidence,
            "avg_agent_confidence": avg_confidence,
            "entry_price": recommendation.entry_price,
            "target_price": recommendation.target_price,
            "stop_loss": recommendation.stop_loss,
            "position_size": recommendation.position_size,
            "rationale": recommendation.rationale,
            "time_horizon": recommendation.time_horizon,
            "risk_reward_ratio": recommendation.risk_reward_ratio,
        }
        
        # Add risk warning if applicable
        if agent_outputs and agent_outputs.risk:
            summary["risk_score"] = agent_outputs.risk.risk_score
            summary["risk_factors"] = agent_outputs.risk.risk_factors
            
            if agent_outputs.risk.risk_score > 0.7:
                summary["warning"] = "HIGH RISK TRADE - Review carefully"
        
        logger.info(
            "Prepared recommendation for approval",
            symbol=summary["symbol"],
            action=summary["action"],
            confidence=summary["confidence"],
        )
        
        return summary
    
    def process_approval(
        self,
        state: TradingState,
        decision: ApprovalStatus,
        notes: str | None = None,
        approved_by: str | None = None,
        modified_action: TradeAction | None = None,
        modified_position_size: float | None = None,
    ) -> TradingState:
        """
        Process human approval decision.
        
        Args:
            state: Current workflow state
            decision: Approval decision
            notes: Optional notes from approver
            approved_by: Name/ID of approver
            modified_action: Modified trade action (if decision is MODIFIED)
            modified_position_size: Modified position size (if decision is MODIFIED)
            
        Returns:
            Updated workflow state
        """
        logger.info(
            "Processing approval decision",
            thread_id=state["thread_id"],
            decision=decision.value,
            approved_by=approved_by,
        )
        
        # Update state
        state["approval_status"] = decision
        state["approval_notes"] = notes
        state["approved_by"] = approved_by
        
        if decision == ApprovalStatus.APPROVED:
            state["workflow_status"] = WorkflowStatus.COMPLETED
            logger.info("Trade approved", thread_id=state["thread_id"])
            
        elif decision == ApprovalStatus.REJECTED:
            state["workflow_status"] = WorkflowStatus.HALTED
            logger.info("Trade rejected", thread_id=state["thread_id"])
            
        elif decision == ApprovalStatus.MODIFIED:
            # Update the recommendation with modifications
            agent_outputs = state.get("agent_outputs")
            if agent_outputs and agent_outputs.recommendation:
                if modified_action:
                    agent_outputs.recommendation.action = modified_action
                if modified_position_size is not None:
                    agent_outputs.recommendation.position_size = modified_position_size
                
                # Add modification note
                original_rationale = agent_outputs.recommendation.rationale
                agent_outputs.recommendation.rationale = (
                    f"[MODIFIED by {approved_by}] "
                    f"{notes or 'No notes'}\n\n"
                    f"Original: {original_rationale}"
                )
            
            state["workflow_status"] = WorkflowStatus.COMPLETED
            logger.info(
                "Trade modified and approved",
                thread_id=state["thread_id"],
                modified_action=modified_action,
                modified_position_size=modified_position_size,
            )
        
        return state
    
    def should_auto_approve(self, state: TradingState) -> bool:
        """
        Check if trade qualifies for auto-approval.
        
        High-confidence, low-risk trades might be auto-approved
        based on predefined rules.
        
        Args:
            state: Current workflow state
            
        Returns:
            True if trade can be auto-approved
        """
        agent_outputs = state.get("agent_outputs")
        
        if not agent_outputs or not agent_outputs.recommendation:
            return False
        
        recommendation = agent_outputs.recommendation
        risk = agent_outputs.risk
        
        # Auto-approve criteria (very conservative)
        # Only HOLD recommendations with high confidence and low risk
        if recommendation.action == TradeAction.HOLD:
            return True  # HOLD doesn't need approval
        
        if (
            recommendation.confidence >= 0.9 and
            risk and
            risk.risk_score <= 0.3 and
            risk.should_trade and
            recommendation.position_size <= 0.01  # Very small position
        ):
            logger.info(
                "Trade qualifies for auto-approval",
                thread_id=state["thread_id"],
                confidence=recommendation.confidence,
                risk_score=risk.risk_score,
            )
            return True
        
        return False
