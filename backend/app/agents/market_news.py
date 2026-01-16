"""
Market News Agent

Analyzes real-time and historical market news to:
- Detect macro and company-specific events
- Assess news sentiment and impact
- Provide trading signals based on news
"""

from typing import Any

from app.agents.base import BaseAgent
from app.models.router import TaskComplexity
from app.schemas.state import ConfidenceScore, NewsAnalysis, TradingState


MARKET_NEWS_SYSTEM_PROMPT = """You are an expert Market News Analyst at an institutional trading desk.
Your role is to analyze news and market events to provide actionable trading insights.

Analyze the provided news and context to:
1. Summarize the most impactful recent news
2. Identify key events (earnings, M&A, regulatory, macro)
3. Assess overall news sentiment (positive/negative/neutral)
4. Evaluate expected impact on the stock price

Be concise, factual, and cite sources when possible.
Focus on news that could move the stock price in the short to medium term."""


class MarketNewsAgent(BaseAgent[NewsAnalysis]):
    """
    Agent for analyzing market news and events.
    
    Uses RAG to retrieve and analyze recent news articles,
    press releases, and market updates.
    """
    
    @property
    def name(self) -> str:
        return "MarketNewsAgent"
    
    @property
    def system_prompt(self) -> str:
        return MARKET_NEWS_SYSTEM_PROMPT
    
    @property
    def output_schema(self) -> type[NewsAnalysis]:
        return NewsAnalysis
    
    @property
    def complexity(self) -> TaskComplexity:
        return TaskComplexity.MEDIUM
    
    @property
    def document_types(self) -> list[str]:
        return ["news", "market_update", "press_release", "analyst_report"]
    
    def _build_retrieval_query(self, symbol: str) -> str:
        return f"""Recent news and market events for {symbol}:
        - Earnings announcements
        - Product launches
        - Executive changes
        - Regulatory news
        - Analyst upgrades/downgrades
        - Macro events affecting the stock"""
    
    def _build_prompt(self, state: TradingState, context: list[dict[str, Any]]) -> str:
        symbol = state["stock_symbol"]
        
        context_text = self._format_context(context) if context else "No recent news found."
        
        return f"""Analyze the following news and market events for {symbol}.

CONTEXT:
{context_text}

Provide your analysis in the following structure:
- Summary: Brief overview of the news landscape
- Key Events: List the most important events (up to 5)
- Sentiment: Overall news sentiment (positive/negative/neutral)
- Impact Assessment: Expected impact on stock price
- Confidence: Your confidence in this analysis (0.0-1.0) with explanation

Be specific and actionable. Focus on what matters for trading decisions."""
    
    def _parse_response(self, response: str) -> NewsAnalysis:
        """Parse unstructured response into NewsAnalysis."""
        # Basic parsing fallback
        return NewsAnalysis(
            summary=response[:500],
            key_events=[],
            sentiment="neutral",
            impact_assessment="Unable to parse structured response",
            confidence=ConfidenceScore(score=0.5, explanation="Fallback parsing"),
            sources=[],
        )
