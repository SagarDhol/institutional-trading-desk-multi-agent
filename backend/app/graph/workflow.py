"""
LangGraph Workflow Assembly

Builds the complete StateGraph for the trading workflow:
- Nodes for each agent
- Parallel execution for analysis agents
- Conditional edges for routing
- Human-in-the-loop interrupt
- Checkpointing for persistence
"""

from typing import Any

import structlog
from langgraph.graph import END, StateGraph

from app.agents.human_approval import HumanApprovalAgent
from app.graph.edges import (
    route_after_approval,
    route_after_retry,
    should_continue_after_aggregate,
    should_continue_after_portfolio,
    should_continue_after_risk,
)
from app.graph.nodes import (
    aggregate_node,
    end_node,
    entry_node,
    fundamental_analysis_node,
    halt_node,
    human_approval_node,
    news_analysis_node,
    portfolio_manager_node,
    retry_node,
    risk_assessment_node,
    sentiment_analysis_node,
    technical_analysis_node,
)
from app.graph.state import GraphState, create_initial_graph_state
from app.persistence.audit import get_audit_trail
from app.persistence.checkpointer import get_checkpointer
from app.schemas.state import ApprovalStatus, TradeAction, WorkflowStatus

logger = structlog.get_logger(__name__)


def build_trading_graph() -> StateGraph:
    """
    Build the complete trading analysis StateGraph.
    
    Graph Structure:
    
    entry → parallel_analysis → aggregate → risk_assessment → portfolio_manager → human_approval → end
                    ↓                ↓              ↓                  ↓
                  retry ←←←←←←←←←←←←←←←←←←←←←←←←←←←←←←←←←←←←←←←←←←←←←←←
                    ↓
                  halt
    
    Returns:
        Compiled StateGraph
    """
    # Create the graph with our state type
    graph = StateGraph(GraphState)
    
    # ==== ADD NODES ====
    
    # Entry point
    graph.add_node("entry", entry_node)
    
    # Parallel analysis nodes
    graph.add_node("news_analysis", news_analysis_node)
    graph.add_node("fundamental_analysis", fundamental_analysis_node)
    graph.add_node("technical_analysis", technical_analysis_node)
    graph.add_node("sentiment_analysis", sentiment_analysis_node)
    
    # Aggregation after parallel analysis
    graph.add_node("aggregate", aggregate_node)
    
    # Risk assessment
    graph.add_node("risk_assessment", risk_assessment_node)
    
    # Portfolio manager (final recommendation)
    graph.add_node("portfolio_manager", portfolio_manager_node)
    
    # Human approval (interrupt node)
    graph.add_node("human_approval", human_approval_node)
    
    # Terminal nodes
    graph.add_node("end", end_node)
    graph.add_node("halt", halt_node)
    
    # Retry node
    graph.add_node("retry", retry_node)
    
    # ==== ADD EDGES ====
    
    # Entry to parallel analysis (fan out)
    graph.add_edge("entry", "news_analysis")
    graph.add_edge("entry", "fundamental_analysis")
    graph.add_edge("entry", "technical_analysis")
    graph.add_edge("entry", "sentiment_analysis")
    
    # Parallel analysis to aggregation (fan in)
    graph.add_edge("news_analysis", "aggregate")
    graph.add_edge("fundamental_analysis", "aggregate")
    graph.add_edge("technical_analysis", "aggregate")
    graph.add_edge("sentiment_analysis", "aggregate")
    
    # Conditional edge after aggregation
    graph.add_conditional_edges(
        "aggregate",
        should_continue_after_aggregate,
        {
            "risk_assessment": "risk_assessment",
            "retry": "retry",
            "halt": "halt",
        }
    )
    
    # Conditional edge after risk assessment
    graph.add_conditional_edges(
        "risk_assessment",
        should_continue_after_risk,
        {
            "portfolio_manager": "portfolio_manager",
            "halt": "halt",
        }
    )
    
    # Conditional edge after portfolio manager
    graph.add_conditional_edges(
        "portfolio_manager",
        should_continue_after_portfolio,
        {
            "human_approval": "human_approval",
            "retry": "retry",
            "halt": "halt",
        }
    )
    
    # Conditional edge after human approval
    graph.add_conditional_edges(
        "human_approval",
        route_after_approval,
        {
            "end": "end",
            "halt": "halt",
            "human_approval": "human_approval",
        }
    )
    
    # Retry routing
    graph.add_conditional_edges(
        "retry",
        route_after_retry,
        {
            "parallel_analysis": "news_analysis",  # Will fan out again
            "halt": "halt",
        }
    )
    
    # Terminal edges
    graph.add_edge("end", END)
    graph.add_edge("halt", END)
    
    # Set entry point
    graph.set_entry_point("entry")
    
    return graph


# Compiled graph singleton
_compiled_graph = None


def get_compiled_graph():
    """
    Get the compiled graph with checkpointing.
    
    Returns:
        Compiled StateGraph ready for execution
    """
    global _compiled_graph
    
    if _compiled_graph is None:
        graph = build_trading_graph()
        checkpointer = get_checkpointer()
        
        _compiled_graph = graph.compile(
            checkpointer=checkpointer,
            interrupt_after=["human_approval"],  # Interrupt AFTER human approval node runs
        )
        
        logger.info("Trading graph compiled successfully")
    
    return _compiled_graph


# ==== WORKFLOW EXECUTION FUNCTIONS ====


async def run_workflow(
    thread_id: str,
    symbol: str,
    metadata: dict[str, Any] | None = None,
) -> GraphState:
    """
    Run the trading analysis workflow.
    
    Args:
        thread_id: Unique workflow identifier
        symbol: Stock symbol to analyze
        metadata: Optional metadata
        
    Returns:
        Final workflow state
    """
    audit = get_audit_trail()
    audit.log_workflow_started(thread_id, symbol, metadata)
    
    graph = get_compiled_graph()
    initial_state = create_initial_graph_state(thread_id, symbol, metadata)
    
    config = {"configurable": {"thread_id": thread_id}}
    
    logger.info(
        "Starting workflow execution",
        thread_id=thread_id,
        symbol=symbol,
    )
    
    try:
        # Run until interrupt or completion
        result = await graph.ainvoke(initial_state, config)
        
        logger.info(
            "Workflow execution paused/completed",
            thread_id=thread_id,
            status=result.get("workflow_status"),
        )
        
        return result
        
    except Exception as e:
        logger.exception("Workflow execution failed", thread_id=thread_id)
        audit.log_workflow_halted(thread_id, symbol, str(e))
        raise


async def get_state(thread_id: str) -> GraphState | None:
    """
    Get current workflow state.
    
    Args:
        thread_id: Workflow identifier
        
    Returns:
        Current state or None if not found
    """
    graph = get_compiled_graph()
    config = {"configurable": {"thread_id": thread_id}}
    
    try:
        state = await graph.aget_state(config)
        if state and state.values:
            return state.values
        return None
    except Exception as e:
        logger.warning(f"Failed to get state: {e}")
        return None


async def resume_with_approval(
    thread_id: str,
    decision: ApprovalStatus,
    notes: str | None = None,
    approved_by: str | None = None,
    modified_action: TradeAction | None = None,
    modified_position_size: float | None = None,
) -> GraphState:
    """
    Resume workflow with human approval decision.
    
    Args:
        thread_id: Workflow identifier
        decision: Approval decision
        notes: Optional notes
        approved_by: Approver identifier
        modified_action: Modified action (if decision is MODIFIED)
        modified_position_size: Modified position size
        
    Returns:
        Updated workflow state
    """
    audit = get_audit_trail()
    audit.log_approval_decision(thread_id, decision.value, approved_by or "unknown", notes)
    
    graph = get_compiled_graph()
    config = {"configurable": {"thread_id": thread_id}}
    
    # Get current state
    current_state = await get_state(thread_id)
    if not current_state:
        raise ValueError(f"Workflow not found: {thread_id}")
    
    # Process approval
    approval_agent = HumanApprovalAgent()
    updated_state = approval_agent.process_approval(
        current_state,
        decision=decision,
        notes=notes,
        approved_by=approved_by,
        modified_action=modified_action,
        modified_position_size=modified_position_size,
    )
    
    # Update state and resume
    await graph.aupdate_state(config, updated_state)
    
    # Run the rest of the graph
    result = await graph.ainvoke(None, config)
    
    logger.info(
        "Workflow resumed after approval",
        thread_id=thread_id,
        decision=decision.value,
        final_status=result.get("workflow_status"),
    )
    
    return result
