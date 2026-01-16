"""
Portfolio Manager Agent

Aggregates all agent outputs and produces final recommendation:
- Synthesizes analysis from all agents
- Weighs conflicting signals
- Produces actionable trade recommendation
"""

from typing import Any

from app.agents.base import BaseAgent
from app.models.router import TaskComplexity
from app.schemas.state import (
    ConfidenceScore,
    TradeAction,
    TradeRecommendation,
    TradingState,
)


PORTFOLIO_MANAGER_SYSTEM_PROMPT = """You are the Lead Portfolio Manager at an institutional trading desk.
Your role is to synthesize all analysis and make the final trading decision.

You have received analysis from:
1. Market News Agent - News and events
2. Fundamental Agent - Financial analysis
3. Technical Agent - Chart analysis
4. Sentiment Agent - Market sentiment
5. Risk Agent - Risk assessment

Your job is to:
1. Weigh all inputs appropriately
2. Identify consensus and conflicts
3. Make the final trading decision
4. Set specific entry, target, and stop-loss levels
5. Determine position size

Provide a clear, actionable recommendation with specific numbers.
Be decisive but acknowledge uncertainty in your confidence score."""


class PortfolioManagerAgent(BaseAgent[TradeRecommendation]):
    """
    Agent for final trade decision.
    
    Synthesizes all agent outputs into a final
    actionable trade recommendation.
    """
    
    @property
    def name(self) -> str:
        return "PortfolioManagerAgent"
    
    @property
    def system_prompt(self) -> str:
        return PORTFOLIO_MANAGER_SYSTEM_PROMPT
    
    @property
    def output_schema(self) -> type[TradeRecommendation]:
        return TradeRecommendation
    
    @property
    def complexity(self) -> TaskComplexity:
        return TaskComplexity.COMPLEX
    
    @property
    def document_types(self) -> list[str] | None:
        # Portfolio manager doesn't need RAG - uses agent outputs
        return None
    
    async def _get_context(self, symbol: str) -> list[dict[str, Any]]:
        # Override - no RAG needed
        return []
    
    def _build_prompt(self, state: TradingState, context: list[dict[str, Any]]) -> str:
        symbol = state["stock_symbol"]
        agent_outputs = state.get("agent_outputs")
        
        analyses = []
        
        if agent_outputs:
            if agent_outputs.news:
                analyses.append(f"""
NEWS ANALYSIS:
- Summary: {agent_outputs.news.summary}
- Sentiment: {agent_outputs.news.sentiment}
- Impact: {agent_outputs.news.impact_assessment}
- Confidence: {agent_outputs.news.confidence.score:.2f}""")
            
            if agent_outputs.fundamental:
                analyses.append(f"""
FUNDAMENTAL ANALYSIS:
- Valuation: {agent_outputs.fundamental.valuation_signal}
- Recommendation: {agent_outputs.fundamental.recommendation.value}
- Strengths: {', '.join(agent_outputs.fundamental.strengths[:3])}
- Weaknesses: {', '.join(agent_outputs.fundamental.weaknesses[:3])}
- Confidence: {agent_outputs.fundamental.confidence.score:.2f}""")
            
            if agent_outputs.technical:
                analyses.append(f"""
TECHNICAL ANALYSIS:
- Trend: {agent_outputs.technical.trend}
- Recommendation: {agent_outputs.technical.recommendation.value}
- Support: {agent_outputs.technical.support_levels}
- Resistance: {agent_outputs.technical.resistance_levels}
- Confidence: {agent_outputs.technical.confidence.score:.2f}""")
            
            if agent_outputs.sentiment:
                analyses.append(f"""
SENTIMENT ANALYSIS:
- Overall: {agent_outputs.sentiment.overall_sentiment:.2f}
- Trend: {agent_outputs.sentiment.sentiment_trend}
- Key Topics: {', '.join(agent_outputs.sentiment.key_topics[:3])}
- Confidence: {agent_outputs.sentiment.confidence.score:.2f}""")
            
            if agent_outputs.risk:
                analyses.append(f"""
RISK ASSESSMENT:
- Risk Score: {agent_outputs.risk.risk_score:.2f}
- Volatility: {agent_outputs.risk.volatility_assessment}
- Position Size: {agent_outputs.risk.position_size_recommendation:.1%}
- Trade Allowed: {agent_outputs.risk.should_trade}
- Risk Factors: {', '.join(agent_outputs.risk.risk_factors[:3])}""")
        
        analysis_text = "\n".join(analyses) if analyses else "No agent analyses available."
        
        return f"""Make the final trading decision for {symbol}.

AGENT ANALYSES:
{analysis_text}

Based on ALL the above analyses, provide your FINAL RECOMMENDATION:

1. Action: buy/sell/hold (or strong_buy/strong_sell for high conviction)
2. Entry Price: Suggested entry price (or null for hold)
3. Target Price: Price target (or null)
4. Stop Loss: Stop loss price (or null)
5. Position Size: Recommended size as % of portfolio (0.0-1.0)
6. Rationale: Detailed explanation synthesizing all inputs
7. Risk/Reward: Expected risk/reward ratio
8. Time Horizon: short-term/medium-term/long-term
9. Confidence: Your overall confidence (0.0-1.0)

Be specific and actionable. Acknowledge any conflicts between analyses."""
    
    def _parse_response(self, response: str) -> TradeRecommendation:
        """Parse unstructured response."""
        return TradeRecommendation(
            action=TradeAction.HOLD,
            symbol="UNKNOWN",
            confidence=0.5,
            entry_price=None,
            target_price=None,
            stop_loss=None,
            position_size=0.02,
            rationale="Unable to parse recommendation",
            risk_reward_ratio=None,
            time_horizon="medium-term",
        )
