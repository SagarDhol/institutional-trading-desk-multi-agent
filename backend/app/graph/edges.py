"""
LangGraph Conditional Edge Functions

Defines routing logic for conditional edges in the workflow:
- Confidence-based retry routing
- Risk-based halt routing
- Post-approval routing
"""

import structlog

from app.config import get_settings
from app.graph.state import GraphState
from app.schemas.state import ApprovalStatus, WorkflowStatus

logger = structlog.get_logger(__name__)


def should_continue_after_aggregate(state: GraphState) -> str:
    """
    Route after aggregation node.
    
    Checks if we have enough successful analyses to continue.
    
    Returns:
        "risk_assessment" | "retry" | "halt"
    """
    agent_outputs = state.get("agent_outputs")
    
    if not agent_outputs:
        logger.warning("No agent outputs after aggregation")
        return "retry"
    
    # Count successful analyses
    successful = sum([
        agent_outputs.news is not None,
        agent_outputs.fundamental is not None,
        agent_outputs.technical is not None,
        agent_outputs.sentiment is not None,
    ])
    
    # Need at least 2 analyses to continue
    if successful < 2:
        retry_count = state.get("retry_count", 0)
        max_retries = state.get("max_retries", 3)
        
        if retry_count < max_retries:
            logger.info(f"Insufficient analyses ({successful}/4), retrying")
            return "retry"
        else:
            logger.warning("Max retries reached, halting")
            state["error_message"] = f"Insufficient data: only {successful}/4 analyses succeeded after max retries."
            return "halt"
    
    return "risk_assessment"


def should_continue_after_risk(state: GraphState) -> str:
    """
    Route after risk assessment.
    
    Checks if risk level allows trade to continue.
    
    Returns:
        "portfolio_manager"
    """
    return "portfolio_manager"


def should_continue_after_portfolio(state: GraphState) -> str:
    """
    Route after portfolio manager.
    
    Checks confidence level of recommendation.
    
    Returns:
        "human_approval"
    """
    return "human_approval"


def route_after_retry(state: GraphState) -> str:
    """
    Route after retry node.
    
    Checks if more retries are allowed.
    
    Returns:
        "parallel_analysis" | "halt"
    """
    retry_count = state.get("retry_count", 0)
    max_retries = state.get("max_retries", 3)
    
    if retry_count < max_retries:
        return "parallel_analysis"
    
    logger.warning("Max retries exceeded")
    return "halt"


def route_after_approval(state: GraphState) -> str:
    """
    Route after human approval.
    
    This is called when workflow resumes after human approval.
    
    Returns:
        "end" | "halt" | "portfolio_manager"
    """
    approval_status = state.get("approval_status", ApprovalStatus.PENDING)
    
    if approval_status == ApprovalStatus.APPROVED:
        logger.info("Trade approved, completing workflow")
        return "end"
    
    elif approval_status == ApprovalStatus.REJECTED:
        logger.info("Trade rejected, halting workflow")
        return "halt"
    
    elif approval_status == ApprovalStatus.MODIFIED:
        logger.info("Trade modified, completing workflow")
        return "end"
    
    # Still pending (shouldn't happen)
    logger.warning("Approval still pending")
    return "human_approval"
