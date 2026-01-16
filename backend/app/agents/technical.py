"""
Technical Analysis Agent

Analyzes price action and technical indicators:
- Multi-timeframe analysis
- Trend identification
- Support/resistance levels
- Technical indicators (RSI, MACD, Bollinger Bands)
"""

from typing import Any

from app.agents.base import BaseAgent
from app.models.router import TaskComplexity
from app.schemas.state import (
    ConfidenceScore,
    TechnicalAnalysis,
    TradeAction,
    TradingState,
)


TECHNICAL_SYSTEM_PROMPT = """You are an Expert Technical Analyst at an institutional trading desk.
Your specialty is analyzing price charts and technical indicators.

Analyze the provided data to:
1. Identify the current trend (bullish/bearish/sideways)
2. Calculate/reference key indicators:
   - RSI (Relative Strength Index)
   - MACD (Moving Average Convergence Divergence)
   - Moving Averages (20, 50, 200 day)
   - Bollinger Bands
   - Volume analysis
3. Identify support and resistance levels
4. Provide a trading recommendation with entry/exit points

Focus on actionable signals. Be specific about price levels.
Consider multiple timeframes (daily, weekly)."""


class TechnicalAnalysisAgent(BaseAgent[TechnicalAnalysis]):
    """
    Agent for technical/chart analysis.
    
    Analyzes price data, patterns, and technical
    indicators to identify trading opportunities.
    """
    
    @property
    def name(self) -> str:
        return "TechnicalAnalysisAgent"
    
    @property
    def system_prompt(self) -> str:
        return TECHNICAL_SYSTEM_PROMPT
    
    @property
    def output_schema(self) -> type[TechnicalAnalysis]:
        return TechnicalAnalysis
    
    @property
    def complexity(self) -> TaskComplexity:
        return TaskComplexity.MEDIUM
    
    @property
    def document_types(self) -> list[str]:
        return ["market_data", "price_analysis", "technical_report"]
    
    def _build_retrieval_query(self, symbol: str) -> str:
        return f"""Technical analysis data for {symbol}:
        - Current price and recent price action
        - RSI, MACD, moving averages
        - Support and resistance levels
        - Volume trends
        - Chart patterns"""
    
    def _build_prompt(self, state: TradingState, context: list[dict[str, Any]]) -> str:
        symbol = state["stock_symbol"]
        
        context_text = self._format_context(context) if context else "No technical data available."
        
        return f"""Perform technical analysis for {symbol}.

MARKET DATA:
{context_text}

Provide your technical analysis:
1. Trend: Current price trend (bullish/bearish/sideways)
2. Indicators: Key technical indicators with values
   - RSI
   - MACD
   - Moving averages
3. Support Levels: Key support prices
4. Resistance Levels: Key resistance prices
5. Recommendation: buy/sell/hold based on technicals
6. Timeframe: Primary timeframe for this analysis
7. Confidence: Your confidence (0.0-1.0) with explanation

Be specific with price levels and indicator values."""
    
    def _parse_response(self, response: str) -> TechnicalAnalysis:
        """Parse unstructured response."""
        return TechnicalAnalysis(
            trend="neutral",
            indicators={},
            support_levels=[],
            resistance_levels=[],
            recommendation=TradeAction.HOLD,
            confidence=ConfidenceScore(score=0.5, explanation="Fallback parsing"),
            timeframe="daily",
        )
