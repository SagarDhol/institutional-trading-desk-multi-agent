"""
LangGraph Node Implementations

Defines all nodes for the trading workflow graph.
Each node is an async function that takes state and returns updates.
"""

import asyncio
from datetime import datetime
from typing import Any

import structlog

from app.agents.fundamental import FundamentalAnalysisAgent
from app.agents.human_approval import HumanApprovalAgent
from app.agents.market_news import MarketNewsAgent
from app.agents.portfolio_manager import PortfolioManagerAgent
from app.agents.risk_management import RiskManagementAgent
from app.agents.sentiment import SentimentAnalysisAgent
from app.agents.technical import TechnicalAnalysisAgent
from langchain_core.messages import AIMessage
from app.graph.state import GraphState
from app.schemas.state import AgentOutputs, WorkflowStatus

logger = structlog.get_logger(__name__)


# Agent instances (created once)
_news_agent = MarketNewsAgent()
_fundamental_agent = FundamentalAnalysisAgent()
_technical_agent = TechnicalAnalysisAgent()
_sentiment_agent = SentimentAnalysisAgent()
_risk_agent = RiskManagementAgent()
_portfolio_agent = PortfolioManagerAgent()
_approval_agent = HumanApprovalAgent()


async def entry_node(state: GraphState) -> dict[str, Any]:
    """
    Entry node - initializes the workflow.
    
    Validates input and prepares state for analysis.
    """
    logger.info(
        "Entering workflow",
        thread_id=state["thread_id"],
        symbol=state["stock_symbol"],
    )
    
    return {
        "current_node": "entry",
        "workflow_status": WorkflowStatus.RUNNING,
        "messages": [AIMessage(content=f"🚀 Initializing institutional trading desk workflow for {state['stock_symbol']}...")],
        "updated_at": datetime.utcnow().isoformat(),
    }


async def news_analysis_node(state: GraphState) -> dict[str, Any]:
    """
    News analysis node - runs MarketNewsAgent.
    """
    logger.info("Running news analysis", symbol=state["stock_symbol"])
    
    try:
        # Convert GraphState to TradingState-compatible dict
        trading_state = _state_to_trading_state(state)
        result = await _news_agent.analyze(trading_state)
        
        return {
            "agent_outputs": AgentOutputs(news=result),
            "current_node": "news_analysis",
            "messages": [AIMessage(content=f"📰 Market news analysis complete. Sentiment: {result.sentiment}. (Confidence: {result.confidence.score*100:.0f}%)")],
            "updated_at": datetime.utcnow().isoformat(),
        }
    except Exception as e:
        logger.exception("News analysis failed")
        return {
            "error_message": f"News analysis failed: {e}",
            "current_node": "news_analysis",
        }


async def fundamental_analysis_node(state: GraphState) -> dict[str, Any]:
    """
    Fundamental analysis node - runs FundamentalAnalysisAgent.
    """
    logger.info("Running fundamental analysis", symbol=state["stock_symbol"])
    
    try:
        trading_state = _state_to_trading_state(state)
        result = await _fundamental_agent.analyze(trading_state)
        
        return {
            "agent_outputs": AgentOutputs(fundamental=result),
            "current_node": "fundamental_analysis",
            "messages": [AIMessage(content=f"📊 Fundamental analysis complete. Signal: {result.valuation_signal}. (Confidence: {result.confidence.score*100:.0f}%)")],
            "updated_at": datetime.utcnow().isoformat(),
        }
    except Exception as e:
        logger.exception("Fundamental analysis failed")
        return {
            "error_message": f"Fundamental analysis failed: {e}",
            "current_node": "fundamental_analysis",
        }


async def technical_analysis_node(state: GraphState) -> dict[str, Any]:
    """
    Technical analysis node - runs TechnicalAnalysisAgent.
    """
    logger.info("Running technical analysis", symbol=state["stock_symbol"])
    
    try:
        trading_state = _state_to_trading_state(state)
        result = await _technical_agent.analyze(trading_state)
        
        return {
            "agent_outputs": AgentOutputs(technical=result),
            "current_node": "technical_analysis",
            "messages": [AIMessage(content=f"📈 Technical analysis complete. Trend: {result.trend}. (Confidence: {result.confidence.score*100:.0f}%)")],
            "updated_at": datetime.utcnow().isoformat(),
        }
    except Exception as e:
        logger.exception("Technical analysis failed")
        return {
            "error_message": f"Technical analysis failed: {e}",
            "current_node": "technical_analysis",
        }


async def sentiment_analysis_node(state: GraphState) -> dict[str, Any]:
    """
    Sentiment analysis node - runs SentimentAnalysisAgent.
    """
    logger.info("Running sentiment analysis", symbol=state["stock_symbol"])
    
    try:
        trading_state = _state_to_trading_state(state)
        result = await _sentiment_agent.analyze(trading_state)
        
        return {
            "agent_outputs": AgentOutputs(sentiment=result),
            "current_node": "sentiment_analysis",
            "messages": [AIMessage(content=f"🎭 Market sentiment analysis complete. Trend: {result.sentiment_trend}. (Confidence: {result.confidence.score*100:.0f}%)")],
            "updated_at": datetime.utcnow().isoformat(),
        }
    except Exception as e:
        logger.exception("Sentiment analysis failed")
        return {
            "error_message": f"Sentiment analysis failed: {e}",
            "current_node": "sentiment_analysis",
        }


async def aggregate_node(state: GraphState) -> dict[str, Any]:
    """
    Aggregation node - combines parallel analysis results.
    
    Runs after all parallel analysis nodes complete.
    """
    logger.info(
        "Aggregating analysis results",
        symbol=state["stock_symbol"],
    )
    
    agent_outputs = state.get("agent_outputs", AgentOutputs())
    
    # Count successful analyses
    successful = sum([
        agent_outputs.news is not None,
        agent_outputs.fundamental is not None,
        agent_outputs.technical is not None,
        agent_outputs.sentiment is not None,
    ])
    
    logger.info(f"Aggregated {successful}/4 analyses")
    
    return {
        "current_node": "aggregate",
        "updated_at": datetime.utcnow().isoformat(),
    }


async def risk_assessment_node(state: GraphState) -> dict[str, Any]:
    """
    Risk assessment node - runs RiskManagementAgent.
    
    Evaluates risk based on all prior analyses.
    """
    logger.info("Running risk assessment", symbol=state["stock_symbol"])
    
    try:
        trading_state = _state_to_trading_state(state)
        result = await _risk_agent.analyze(trading_state)
        
        return {
            "agent_outputs": AgentOutputs(risk=result),
            "current_node": "risk_assessment",
            "messages": [AIMessage(content=f"🛡️ Risk assessment complete. Risk Score: {result.risk_score:.2f}. Trade Allowed: {result.should_trade}")],
            "updated_at": datetime.utcnow().isoformat(),
        }
    except Exception as e:
        logger.exception("Risk assessment failed")
        return {
            "error_message": f"Risk assessment failed: {e}",
            "current_node": "risk_assessment",
        }


async def portfolio_manager_node(state: GraphState) -> dict[str, Any]:
    """
    Portfolio manager node - produces final recommendation.
    
    Synthesizes all analyses into actionable recommendation.
    """
    logger.info("Running portfolio manager", symbol=state["stock_symbol"])
    
    try:
        trading_state = _state_to_trading_state(state)
        result = await _portfolio_agent.analyze(trading_state)
        
        # Update symbol in recommendation
        if result:
            result.symbol = state["stock_symbol"]
        
        # Fallback if recommendation is missing (to ensure UI works)
        if not result:
            result = TradeRecommendation(
                action=TradeAction.HOLD,
                symbol=state["stock_symbol"],
                confidence=0.5,
                position_size=0.0,
                rationale="The automated portfolio manager could not reach a high-conviction consensus from the available agent intelligence. Initiating safety protocol: Recommended HOLD with 0% position increase until further analysis is available.",
                time_horizon="short-term"
            )

        return {
            "agent_outputs": AgentOutputs(recommendation=result),
            "current_node": "portfolio_manager",
            "messages": [AIMessage(content=f"💼 Portfolio manager finalized recommendation: {result.action.value.upper()} {result.symbol}. (Confidence: {result.confidence*100:.0f}%)")],
            "updated_at": datetime.utcnow().isoformat(),
        }
    except Exception as e:
        logger.exception("Portfolio manager failed")
        return {
            "error_message": f"Portfolio manager failed: {e}",
            "current_node": "portfolio_manager",
        }


async def human_approval_node(state: GraphState) -> dict[str, Any]:
    """
    Human approval node - prepares for human review.
    
    This is an interrupt node - the workflow pauses here
    until human approval is received.
    """
    logger.info(
        "Awaiting human approval",
        thread_id=state["thread_id"],
        symbol=state["stock_symbol"],
    )
    
    # Prepare summary for human review
    summary = _approval_agent.prepare_for_approval(_state_to_trading_state(state))
    
    return {
        "current_node": "human_approval",
        "workflow_status": WorkflowStatus.AWAITING_APPROVAL,
        "messages": [AIMessage(content="⏸️ Analysis complete. Awaiting human-in-the-loop review to finalize execution.")],
        "updated_at": datetime.utcnow().isoformat(),
        "metadata": {**state.get("metadata", {}), "approval_summary": summary},
    }


async def end_node(state: GraphState) -> dict[str, Any]:
    """
    End node - finalizes the workflow.
    """
    logger.info(
        "Workflow complete",
        thread_id=state["thread_id"],
        symbol=state["stock_symbol"],
        status=state.get("workflow_status"),
    )
    
    return {
        "current_node": "end",
        "messages": [AIMessage(content="✅ Workflow completed successfully.")],
        "updated_at": datetime.utcnow().isoformat(),
    }


async def halt_node(state: GraphState) -> dict[str, Any]:
    """
    Halt node - stops workflow due to risk or failure.
    """
    error_message = state.get("error_message")
    
    # If halted by risk, capture that as the error message for display
    risk = state.get("agent_outputs", {}).get("risk")
    if risk and not risk.get("should_trade"):
        error_message = risk.get("block_reason")
    
    logger.warning(
        "Workflow halted",
        thread_id=state["thread_id"],
        symbol=state["stock_symbol"],
        reason=error_message,
    )
    
    return {
        "current_node": "halt",
        "workflow_status": WorkflowStatus.HALTED,
        "error_message": error_message,
        "messages": [AIMessage(content=f"🛑 Workflow halted: {error_message}")],
        "updated_at": datetime.utcnow().isoformat(),
    }


async def retry_node(state: GraphState) -> dict[str, Any]:
    """
    Retry node - increments retry counter.
    """
    current_retry = state.get("retry_count", 0)
    new_retry = current_retry + 1
    
    logger.info(
        "Retry attempt",
        thread_id=state["thread_id"],
        retry_count=new_retry,
        max_retries=state.get("max_retries", 3),
    )
    
    return {
        "current_node": "retry",
        "retry_count": new_retry,
        "error_message": None,  # Clear previous error
        "updated_at": datetime.utcnow().isoformat(),
    }


def _state_to_trading_state(state: GraphState) -> dict[str, Any]:
    """Convert GraphState to dict compatible with TradingState."""
    return {
        "thread_id": state.get("thread_id", ""),
        "stock_symbol": state.get("stock_symbol", ""),
        "agent_outputs": state.get("agent_outputs", AgentOutputs()),
        "messages": state.get("messages", []),
        "current_node": state.get("current_node", ""),
        "workflow_status": state.get("workflow_status", WorkflowStatus.RUNNING),
        "approval_status": state.get("approval_status"),
        "retry_count": state.get("retry_count", 0),
        "max_retries": state.get("max_retries", 3),
        "error_message": state.get("error_message"),
        "started_at": state.get("started_at", ""),
        "updated_at": state.get("updated_at", ""),
        "metadata": state.get("metadata", {}),
    }
