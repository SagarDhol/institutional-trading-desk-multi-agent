"""
Hallucination Verification

Implements verification of LLM outputs against source documents:
- Citation checking
- Fact verification
- Confidence scoring
"""

from typing import Any

import structlog
from langchain_core.messages import HumanMessage, SystemMessage

from app.config import get_settings
from app.models.router import TaskComplexity, get_model_router
from app.utils.exceptions import HallucinationDetectedError

logger = structlog.get_logger(__name__)


VERIFICATION_PROMPT = """You are a fact-checker for financial analysis. Given a claim and source documents,
determine if the claim is supported by the sources.

Evaluate:
1. Is the claim factually accurate according to the sources?
2. Are any numbers or statistics correctly cited?
3. Is the interpretation reasonable?

Respond in this exact format:
SUPPORTED: [yes/no/partial]
CONFIDENCE: [0.0-1.0]
ISSUES: [list any issues or "none"]"""


class HallucinationVerifier:
    """
    Verifies LLM outputs against source documents.
    
    Helps prevent hallucinations by checking if generated
    content is supported by the retrieved context.
    """
    
    def __init__(self) -> None:
        self._settings = get_settings()
        self._router = get_model_router()
    
    async def verify(
        self,
        claim: str,
        sources: list[dict[str, Any]],
        min_confidence: float | None = None,
    ) -> dict[str, Any]:
        """
        Verify a claim against source documents.
        
        Args:
            claim: The statement to verify
            sources: Source documents used to generate the claim
            min_confidence: Minimum confidence threshold
            
        Returns:
            Verification result with supported status and confidence
            
        Raises:
            HallucinationDetectedError: If claim is not supported
        """
        min_confidence = min_confidence or self._settings.reliability.min_confidence_threshold
        
        if not sources:
            logger.warning("No sources provided for verification")
            return {
                "supported": False,
                "confidence": 0.0,
                "issues": ["No source documents provided"],
            }
        
        # Build source context
        source_context = self._format_sources(sources)
        
        messages = [
            SystemMessage(content=VERIFICATION_PROMPT),
            HumanMessage(content=f"Claim to verify:\n{claim}\n\nSource documents:\n{source_context}"),
        ]
        
        try:
            response, _ = await self._router.invoke(
                messages,
                complexity=TaskComplexity.MEDIUM,
                temperature=0,
            )
            
            result = self._parse_response(response.content)
            
            logger.debug(
                "Verification complete",
                supported=result["supported"],
                confidence=result["confidence"],
            )
            
            # Raise error if below threshold
            if result["confidence"] < min_confidence and not result["supported"]:
                raise HallucinationDetectedError(
                    f"Claim not sufficiently supported (confidence: {result['confidence']:.2f})",
                    details={
                        "claim": claim[:200],
                        "issues": result["issues"],
                    },
                )
            
            return result
            
        except HallucinationDetectedError:
            raise
        except Exception as e:
            logger.exception("Verification failed")
            # On error, return uncertain result
            return {
                "supported": None,
                "confidence": 0.5,
                "issues": [f"Verification error: {e}"],
            }
    
    def _format_sources(self, sources: list[dict[str, Any]], max_length: int = 4000) -> str:
        """Format source documents for verification."""
        formatted = []
        total_length = 0
        
        for i, source in enumerate(sources):
            text = source.get("metadata", {}).get("text", "")
            source_name = source.get("metadata", {}).get("source", f"Source {i+1}")
            
            entry = f"[{source_name}]: {text}"
            
            if total_length + len(entry) > max_length:
                break
            
            formatted.append(entry)
            total_length += len(entry)
        
        return "\n\n".join(formatted)
    
    def _parse_response(self, response: str) -> dict[str, Any]:
        """Parse verification response."""
        result = {
            "supported": None,
            "confidence": 0.5,
            "issues": [],
        }
        
        lines = response.strip().split("\n")
        
        for line in lines:
            line = line.strip()
            
            if line.startswith("SUPPORTED:"):
                value = line.split(":", 1)[1].strip().lower()
                result["supported"] = value == "yes"
                
            elif line.startswith("CONFIDENCE:"):
                try:
                    value = line.split(":", 1)[1].strip()
                    result["confidence"] = float(value)
                except ValueError:
                    pass
                    
            elif line.startswith("ISSUES:"):
                issues_text = line.split(":", 1)[1].strip()
                if issues_text.lower() != "none":
                    result["issues"] = [issues_text]
        
        return result
    
    async def verify_agent_output(
        self,
        agent_name: str,
        output: dict[str, Any],
        sources: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """
        Verify an agent's complete output.
        
        Extracts key claims from the output and verifies each.
        
        Args:
            agent_name: Name of the agent
            output: Agent output dictionary
            sources: Sources used by the agent
            
        Returns:
            Verification summary
        """
        # Extract verifiable claims from output
        claims = self._extract_claims(output)
        
        if not claims:
            return {"verified": True, "claim_results": []}
        
        results = []
        for claim in claims:
            try:
                result = await self.verify(claim, sources)
                results.append({
                    "claim": claim[:100],
                    **result,
                })
            except HallucinationDetectedError as e:
                results.append({
                    "claim": claim[:100],
                    "supported": False,
                    "confidence": 0.0,
                    "issues": e.details.get("issues", []),
                })
        
        # Overall verification
        supported_count = sum(1 for r in results if r.get("supported"))
        
        return {
            "verified": supported_count == len(results),
            "supported_ratio": supported_count / len(results) if results else 1.0,
            "claim_results": results,
        }
    
    def _extract_claims(self, output: dict[str, Any]) -> list[str]:
        """Extract verifiable claims from agent output."""
        claims = []
        
        # Extract from common output fields
        if "summary" in output:
            claims.append(output["summary"])
        
        if "rationale" in output:
            claims.append(output["rationale"])
        
        if "key_events" in output:
            claims.extend(output["key_events"][:3])  # Top 3 events
        
        if "strengths" in output:
            claims.extend(output["strengths"][:2])
        
        if "weaknesses" in output:
            claims.extend(output["weaknesses"][:2])
        
        return claims


# Singleton
_verifier: HallucinationVerifier | None = None


def get_verifier() -> HallucinationVerifier:
    """Get singleton verifier."""
    global _verifier
    if _verifier is None:
        _verifier = HallucinationVerifier()
    return _verifier
