"""
Fundamental Analysis Agent

Analyzes financial statements and fundamentals:
- Income statement, balance sheet, cash flow
- Key valuation metrics
- Growth trends and quality of earnings
"""

from typing import Any

from app.agents.base import BaseAgent
from app.models.router import TaskComplexity
from app.schemas.state import (
    ConfidenceScore,
    FundamentalAnalysis,
    TradeAction,
    TradingState,
)


FUNDAMENTAL_SYSTEM_PROMPT = """You are a Senior Fundamental Analyst at an institutional trading desk.
Your expertise is in analyzing financial statements and company fundamentals.

Analyze the provided financial data to:
1. Assess valuation (undervalued/overvalued/fair value)
2. Calculate or reference key metrics (P/E, P/S, EV/EBITDA, ROE, etc.)
3. Identify fundamental strengths
4. Identify fundamental weaknesses
5. Provide a trading recommendation

Focus on:
- Quality of earnings
- Revenue growth trends
- Margin expansion/contraction
- Balance sheet strength
- Cash flow generation
- Competitive position

Be quantitative when possible. Reference specific numbers from the financials."""


class FundamentalAnalysisAgent(BaseAgent[FundamentalAnalysis]):
    """
    Agent for fundamental/financial analysis.
    
    Analyzes 10-K, 10-Q, earnings reports and other
    financial documents to assess company value.
    """
    
    @property
    def name(self) -> str:
        return "FundamentalAnalysisAgent"
    
    @property
    def system_prompt(self) -> str:
        return FUNDAMENTAL_SYSTEM_PROMPT
    
    @property
    def output_schema(self) -> type[FundamentalAnalysis]:
        return FundamentalAnalysis
    
    @property
    def complexity(self) -> TaskComplexity:
        # Fundamental analysis requires careful reasoning
        return TaskComplexity.COMPLEX
    
    @property
    def document_types(self) -> list[str]:
        return ["10k", "10q", "earnings", "financial_statement", "annual_report"]
    
    def _build_retrieval_query(self, symbol: str) -> str:
        return f"""Financial data and fundamentals for {symbol}:
        - Revenue and earnings
        - Profit margins
        - Balance sheet details
        - Cash flow statement
        - Key ratios (P/E, P/S, ROE)
        - Management guidance
        - Analyst estimates"""
    
    def _build_prompt(self, state: TradingState, context: list[dict[str, Any]]) -> str:
        symbol = state["stock_symbol"]
        
        context_text = self._format_context(context) if context else "No financial data found."
        
        return f"""Perform fundamental analysis for {symbol}.

FINANCIAL DATA:
{context_text}

Provide your analysis:
1. Valuation Signal: Is the stock undervalued, overvalued, or fairly valued?
2. Key Metrics: List key financial metrics with values
3. Strengths: Up to 3 fundamental strengths
4. Weaknesses: Up to 3 fundamental weaknesses
5. Recommendation: buy/sell/hold based on fundamentals
6. Confidence: Your confidence (0.0-1.0) with explanation

Support your analysis with specific numbers and comparisons."""
    
    def _parse_response(self, response: str) -> FundamentalAnalysis:
        """Parse unstructured response."""
        return FundamentalAnalysis(
            valuation_signal="fair",
            key_metrics={},
            strengths=[],
            weaknesses=[],
            recommendation=TradeAction.HOLD,
            confidence=ConfidenceScore(score=0.5, explanation="Fallback parsing"),
        )
