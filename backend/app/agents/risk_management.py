"""
Risk Management Agent

Assesses and manages trading risk:
- Volatility analysis
- Drawdown risk
- Position sizing
- Trade blocking capability
"""

from typing import Any

from app.agents.base import BaseAgent
from app.models.router import TaskComplexity
from app.schemas.state import ConfidenceScore, RiskAssessment, TradingState


RISK_MANAGEMENT_SYSTEM_PROMPT = """You are the Chief Risk Officer at an institutional trading desk.
Your primary responsibility is to protect capital and manage risk.

Evaluate risk based on:
1. Volatility (historical and implied)
2. Maximum drawdown potential
3. Correlation to market/sector
4. Liquidity risk
5. Event risk (earnings, FDA, etc.)
6. Position concentration risk

You have the authority to BLOCK trades if risk is unacceptable.

Provide:
1. Overall risk score (0.0 = low risk, 1.0 = extreme risk)
2. Volatility assessment (Low/Medium/High/Extreme)
3. Key risk factors
4. Recommended position size (as % of portfolio)
5. Decision: Should this trade proceed?

Be conservative. Capital preservation is paramount."""


class RiskManagementAgent(BaseAgent[RiskAssessment]):
    """
    Agent for risk assessment.
    
    Evaluates trade risk and can block trades
    that exceed risk parameters.
    """
    
    @property
    def name(self) -> str:
        return "RiskManagementAgent"
    
    @property
    def system_prompt(self) -> str:
        return RISK_MANAGEMENT_SYSTEM_PROMPT
    
    @property
    def output_schema(self) -> type[RiskAssessment]:
        return RiskAssessment
    
    @property
    def complexity(self) -> TaskComplexity:
        return TaskComplexity.COMPLEX
    
    @property
    def document_types(self) -> list[str]:
        return ["market_data", "risk_report", "volatility_data"]
    
    def _build_retrieval_query(self, symbol: str) -> str:
        return f"""Risk data for {symbol}:
        - Historical volatility
        - Implied volatility
        - Beta and correlation
        - Maximum drawdown history
        - Upcoming events and catalysts
        - Liquidity metrics"""
    
    def _build_prompt(self, state: TradingState, context: list[dict[str, Any]]) -> str:
        symbol = state["stock_symbol"]
        
        # Include other agent outputs for risk assessment
        agent_outputs = state.get("agent_outputs")
        other_analyses = ""
        
        if agent_outputs:
            if agent_outputs.news:
                other_analyses += f"\nNews Summary: {agent_outputs.news.summary}"
            if agent_outputs.technical:
                other_analyses += f"\nTechnical Trend: {agent_outputs.technical.trend}"
            if agent_outputs.sentiment:
                other_analyses += f"\nSentiment: {agent_outputs.sentiment.overall_sentiment}"
        
        context_text = self._format_context(context) if context else "No risk data available."
        
        return f"""Perform risk assessment for a potential trade in {symbol}.

RISK DATA:
{context_text}

OTHER AGENT ANALYSES:{other_analyses}

Evaluate the risk and provide:
1. Risk Score: Overall risk from 0.0 (low) to 1.0 (extreme)
2. Volatility Assessment: Low/Medium/High/Extreme
3. Risk Factors: List key risk factors (up to 5)
4. Drawdown Risk: Estimated maximum drawdown risk (0.0-1.0)
5. Position Size: Recommended position as % of portfolio (0.0-1.0)
6. Trade Decision: Should this trade proceed? (true/false)
7. Block Reason: If blocking, explain why

Be conservative. Err on the side of caution."""
    
    def _parse_response(self, response: str) -> RiskAssessment:
        """Parse unstructured response."""
        return RiskAssessment(
            risk_score=0.5,
            volatility_assessment="medium",
            risk_factors=["Unable to parse risk factors"],
            drawdown_risk=0.5,
            position_size_recommendation=0.02,
            should_trade=False,
            block_reason="Risk assessment failed to parse properly",
        )
