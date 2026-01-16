"""
Sentiment Analysis Agent

Analyzes market sentiment from multiple sources:
- News sentiment
- Social media sentiment
- Analyst sentiment
- Options market sentiment
"""

from typing import Any

from app.agents.base import BaseAgent
from app.models.router import TaskComplexity
from app.schemas.state import ConfidenceScore, SentimentAnalysis, TradingState


SENTIMENT_SYSTEM_PROMPT = """You are a Sentiment Analysis Specialist at an institutional trading desk.
Your expertise is in gauging market sentiment from multiple data sources.

Analyze sentiment from:
1. News articles and headlines
2. Social media (Twitter, Reddit, StockTwits)
3. Analyst reports and ratings
4. Options market (put/call ratios, unusual activity)

Provide:
1. Overall sentiment score (-1.0 to 1.0, where -1 is extremely bearish, 1 is extremely bullish)
2. News sentiment breakdown
3. Social sentiment breakdown
4. Sentiment trend (improving/declining/stable)
5. Key topics being discussed

Consider contrarian indicators - extreme sentiment can signal reversals.
Be objective and data-driven in your assessment."""


class SentimentAnalysisAgent(BaseAgent[SentimentAnalysis]):
    """
    Agent for sentiment analysis.
    
    Aggregates sentiment signals from news, social media,
    and other sources to gauge market mood.
    """
    
    @property
    def name(self) -> str:
        return "SentimentAnalysisAgent"
    
    @property
    def system_prompt(self) -> str:
        return SENTIMENT_SYSTEM_PROMPT
    
    @property
    def output_schema(self) -> type[SentimentAnalysis]:
        return SentimentAnalysis
    
    @property
    def complexity(self) -> TaskComplexity:
        return TaskComplexity.MEDIUM
    
    @property
    def document_types(self) -> list[str]:
        return ["news", "social", "analyst_report", "market_update"]
    
    def _build_retrieval_query(self, symbol: str) -> str:
        return f"""Sentiment data for {symbol}:
        - News sentiment and headlines
        - Social media mentions and sentiment
        - Analyst ratings and target prices
        - Retail vs institutional sentiment
        - Options activity and sentiment"""
    
    def _build_prompt(self, state: TradingState, context: list[dict[str, Any]]) -> str:
        symbol = state["stock_symbol"]
        
        context_text = self._format_context(context) if context else "No sentiment data available."
        
        return f"""Analyze market sentiment for {symbol}.

SENTIMENT DATA:
{context_text}

Provide your sentiment analysis:
1. Overall Sentiment: Score from -1.0 (extremely bearish) to 1.0 (extremely bullish)
2. News Sentiment: Score for news-based sentiment (-1.0 to 1.0)
3. Social Sentiment: Score for social media sentiment (-1.0 to 1.0)
4. Sentiment Trend: Is sentiment improving, declining, or stable?
5. Key Topics: What are the main topics driving sentiment?
6. Confidence: Your confidence (0.0-1.0) with explanation

Consider if extreme sentiment might be a contrarian indicator."""
    
    def _parse_response(self, response: str) -> SentimentAnalysis:
        """Parse unstructured response."""
        return SentimentAnalysis(
            overall_sentiment=0.0,
            news_sentiment=0.0,
            social_sentiment=0.0,
            sentiment_trend="stable",
            key_topics=[],
            confidence=ConfidenceScore(score=0.5, explanation="Fallback parsing"),
        )
