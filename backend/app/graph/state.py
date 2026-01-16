"""
LangGraph State Definition

Defines the typed state structure for the trading workflow.
Uses TypedDict with channel reducers for proper state management.
"""

from datetime import datetime
from typing import Annotated, Any, TypedDict

from langgraph.graph import add_messages

from app.schemas.state import (
    AgentOutputs,
    ApprovalStatus,
    WorkflowStatus,
)


def merge_agent_outputs(
    existing: AgentOutputs | None,
    new: AgentOutputs | None,
) -> AgentOutputs:
    """
    Reducer for agent outputs.
    
    Merges new outputs into existing, preferring non-None new values.
    This allows parallel agents to update their respective fields.
    """
    if existing is None and new is None:
        return AgentOutputs()
    if existing is None:
        return new or AgentOutputs()
    if new is None:
        return existing
    
    return AgentOutputs(
        news=new.news if new.news is not None else existing.news,
        fundamental=new.fundamental if new.fundamental is not None else existing.fundamental,
        technical=new.technical if new.technical is not None else existing.technical,
        sentiment=new.sentiment if new.sentiment is not None else existing.sentiment,
        risk=new.risk if new.risk is not None else existing.risk,
        recommendation=new.recommendation if new.recommendation is not None else existing.recommendation,
    )


def update_retry_count(existing: int, new: int) -> int:
    """Reducer for retry count - takes the maximum."""
    return max(existing, new)


def pick_last(existing: Any, new: Any) -> Any:
    """Last-write-wins reducer for parallel updates."""
    return new


def merge_errors(existing: str | None, new: str | None) -> str | None:
    """Merges multiple error messages into a single string."""
    if not existing:
        return new
    if not new:
        return existing
    if new in existing:
        return existing
    return f"{existing}\n{new}"


class GraphState(TypedDict, total=False):
    """
    LangGraph state for the trading workflow.
    
    This is the state that flows through all nodes in the graph.
    Each key can have a reducer for handling parallel updates.
    """
    
    # Core identifiers - no reducer, last write wins
    thread_id: str
    stock_symbol: str
    
    # Agent outputs - uses merge reducer for parallel updates
    agent_outputs: Annotated[AgentOutputs, merge_agent_outputs]
    
    # Messages for conversation - uses add_messages reducer
    messages: Annotated[list[Any], add_messages]
    
    # Workflow tracking
    current_node: Annotated[str, pick_last]
    workflow_status: Annotated[WorkflowStatus, pick_last]
    approval_status: Annotated[ApprovalStatus, pick_last]
    
    # Retry tracking - uses max reducer
    retry_count: Annotated[int, update_retry_count]
    max_retries: int
    
    # Error tracking
    error_message: Annotated[str | None, merge_errors]
    
    # Timestamps
    started_at: str
    updated_at: Annotated[str, pick_last]
    
    # Human approval data
    approval_notes: str | None
    approved_by: str | None
    
    # Additional metadata
    metadata: dict[str, Any]


def create_initial_graph_state(
    thread_id: str,
    stock_symbol: str,
    metadata: dict[str, Any] | None = None,
) -> GraphState:
    """
    Create initial state for a new workflow.
    
    Args:
        thread_id: Unique workflow identifier
        stock_symbol: Stock ticker to analyze
        metadata: Optional metadata
        
    Returns:
        Initial GraphState
    """
    now = datetime.utcnow().isoformat()
    
    return GraphState(
        thread_id=thread_id,
        stock_symbol=stock_symbol.upper(),
        agent_outputs=AgentOutputs(),
        messages=[],
        current_node="entry",
        workflow_status=WorkflowStatus.RUNNING,
        approval_status=ApprovalStatus.PENDING,
        retry_count=0,
        max_retries=3,
        error_message=None,
        started_at=now,
        updated_at=now,
        approval_notes=None,
        approved_by=None,
        metadata=metadata or {},
    )
