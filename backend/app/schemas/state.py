"""
LangGraph State Definitions

Defines the global state structure for the trading workflow using TypedDict.
This state flows through all nodes in the graph and accumulates agent outputs.
"""

from datetime import datetime
from enum import Enum
from typing import Annotated, Any, TypedDict

from langgraph.graph.message import add_messages
from pydantic import BaseModel, Field


class TradeAction(str, Enum):
    """Possible trade actions."""
    
    BUY = "buy"
    SELL = "sell"
    HOLD = "hold"
    STRONG_BUY = "strong_buy"
    STRONG_SELL = "strong_sell"


class ApprovalStatus(str, Enum):
    """Human approval status."""
    
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    MODIFIED = "modified"


class WorkflowStatus(str, Enum):
    """Overall workflow status."""
    
    RUNNING = "running"
    AWAITING_APPROVAL = "awaiting_approval"
    COMPLETED = "completed"
    HALTED = "halted"
    FAILED = "failed"


# =============================================================================
# Agent Output Models (Pydantic for validation)
# =============================================================================


class ConfidenceScore(BaseModel):
    """Confidence score with explanation."""
    
    score: float = Field(ge=0.0, le=1.0, description="Confidence score 0-1")
    explanation: str = Field(description="Reasoning for the confidence level")


class NewsAnalysis(BaseModel):
    """Output from Market News Agent."""
    
    summary: str = Field(description="Summary of relevant news")
    key_events: list[str] = Field(default_factory=list, description="Key market events")
    sentiment: str = Field(description="Overall news sentiment: positive/negative/neutral")
    impact_assessment: str = Field(description="Expected impact on stock")
    confidence: ConfidenceScore
    sources: list[str] = Field(default_factory=list, description="News sources used")


class FundamentalAnalysis(BaseModel):
    """Output from Fundamental Analysis Agent."""
    
    valuation_signal: str = Field(description="Undervalued/Overvalued/Fair")
    key_metrics: dict[str, float] = Field(default_factory=dict, description="Key financial metrics")
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    recommendation: TradeAction
    confidence: ConfidenceScore


class TechnicalAnalysis(BaseModel):
    """Output from Technical Analysis Agent."""
    
    trend: str = Field(description="Current price trend")
    indicators: dict[str, Any] = Field(default_factory=dict, description="Technical indicators")
    support_levels: list[float] = Field(default_factory=list)
    resistance_levels: list[float] = Field(default_factory=list)
    recommendation: TradeAction
    confidence: ConfidenceScore
    timeframe: str = Field(default="daily", description="Analysis timeframe")


class SentimentAnalysis(BaseModel):
    """Output from Sentiment Analysis Agent."""
    
    overall_sentiment: float = Field(ge=-1.0, le=1.0, description="Sentiment score -1 to 1")
    news_sentiment: float = Field(ge=-1.0, le=1.0)
    social_sentiment: float = Field(ge=-1.0, le=1.0)
    sentiment_trend: str = Field(description="Improving/Declining/Stable")
    key_topics: list[str] = Field(default_factory=list)
    confidence: ConfidenceScore


class RiskAssessment(BaseModel):
    """Output from Risk Management Agent."""
    
    risk_score: float = Field(ge=0.0, le=1.0, description="Overall risk score 0-1")
    volatility_assessment: str = Field(description="Low/Medium/High/Extreme")
    risk_factors: list[str] = Field(default_factory=list)
    drawdown_risk: float = Field(ge=0.0, le=1.0)
    position_size_recommendation: float = Field(ge=0.0, le=1.0, description="Recommended position as % of portfolio")
    should_trade: bool = Field(description="Whether trade should be allowed")
    block_reason: str | None = Field(default=None, description="Reason if trade is blocked")


class TradeRecommendation(BaseModel):
    """Final recommendation from Portfolio Manager Agent."""
    
    action: TradeAction
    symbol: str
    confidence: float = Field(ge=0.0, le=1.0)
    entry_price: float | None = Field(default=None)
    target_price: float | None = Field(default=None)
    stop_loss: float | None = Field(default=None)
    position_size: float = Field(ge=0.0, le=1.0, description="Position as % of portfolio")
    rationale: str = Field(description="Detailed reasoning for the recommendation")
    risk_reward_ratio: float | None = Field(default=None)
    time_horizon: str = Field(default="medium-term")


# =============================================================================
# Aggregated Agent Outputs
# =============================================================================


class AgentOutputs(BaseModel):
    """Container for all agent outputs."""
    
    news: NewsAnalysis | None = None
    fundamental: FundamentalAnalysis | None = None
    technical: TechnicalAnalysis | None = None
    sentiment: SentimentAnalysis | None = None
    risk: RiskAssessment | None = None
    recommendation: TradeRecommendation | None = None


# =============================================================================
# LangGraph State (TypedDict)
# =============================================================================


def merge_agent_outputs(
    existing: AgentOutputs | None,
    new: AgentOutputs | None,
) -> AgentOutputs:
    """Merge agent outputs, preferring newer values."""
    if existing is None:
        return new or AgentOutputs()
    if new is None:
        return existing
    
    return AgentOutputs(
        news=new.news or existing.news,
        fundamental=new.fundamental or existing.fundamental,
        technical=new.technical or existing.technical,
        sentiment=new.sentiment or existing.sentiment,
        risk=new.risk or existing.risk,
        recommendation=new.recommendation or existing.recommendation,
    )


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


class TradingState(TypedDict, total=False):
    """
    Global state for the trading workflow.
    
    This TypedDict defines the structure of state that flows through
    all nodes in the LangGraph. Each field can be updated by nodes.
    
    Attributes:
        thread_id: Unique identifier for this workflow instance
        stock_symbol: Stock ticker being analyzed
        agent_outputs: Accumulated outputs from all agents
        messages: Conversation messages (with add_messages reducer)
        current_node: Current node in the graph
        workflow_status: Overall workflow status
        approval_status: Human approval status
        retry_count: Number of retries attempted
        error_message: Last error message if any
        started_at: Workflow start timestamp
        updated_at: Last update timestamp
        metadata: Additional metadata
    """
    
    # Core identifiers
    thread_id: str
    stock_symbol: str
    
    # Agent outputs (accumulated)
    agent_outputs: AgentOutputs
    
    # Conversation messages
    messages: Annotated[list[Any], add_messages]
    
    # Workflow tracking
    current_node: Annotated[str, pick_last]
    workflow_status: Annotated[WorkflowStatus, pick_last]
    approval_status: Annotated[ApprovalStatus, pick_last]
    retry_count: int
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


def create_initial_state(
    thread_id: str,
    stock_symbol: str,
    max_retries: int = 3,
) -> TradingState:
    """
    Create initial state for a new trading workflow.
    
    Args:
        thread_id: Unique workflow identifier
        stock_symbol: Stock ticker to analyze
        max_retries: Maximum retry attempts allowed
        
    Returns:
        Initialized TradingState
    """
    now = datetime.utcnow().isoformat()
    
    return TradingState(
        thread_id=thread_id,
        stock_symbol=stock_symbol.upper(),
        agent_outputs=AgentOutputs(),
        messages=[],
        current_node="entry",
        workflow_status=WorkflowStatus.RUNNING,
        approval_status=ApprovalStatus.PENDING,
        retry_count=0,
        max_retries=max_retries,
        error_message=None,
        started_at=now,
        updated_at=now,
        approval_notes=None,
        approved_by=None,
        metadata={},
    )
