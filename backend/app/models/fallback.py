"""
LLM Fallback Chain

Manages LLM providers. Currently strictly Groq-based.
"""

import structlog

from app.models.llm_providers import (
    LLMProvider,
    get_groq_provider,
)

logger = structlog.get_logger(__name__)


class FallbackChain:
    """
    Fallback chain for LLM providers.

    Currently strictly Groq-based.
    """

    def __init__(self) -> None:
        self._providers: list[LLMProvider] = []
        self._initialize_chain()

    def _initialize_chain(self) -> None:
        """Initialize the chain based on availability."""
        groq = get_groq_provider()
        if groq.is_available:
            self._providers.append(groq)
            logger.info("Groq provider available")
        else:
            logger.warning("Groq provider is NOT available!")

    @property
    def available_providers(self) -> list[str]:
        """List of available provider names."""
        return [p.name for p in self._providers]

    @property
    def primary_provider(self) -> LLMProvider | None:
        """Get the primary provider."""
        return self._providers[0] if self._providers else None

    async def invoke_with_fallback(
        self,
        messages: list,
        **kwargs,
    ) -> tuple:
        """
        Invoke with Groq.

        Returns:
            Tuple of (response, provider_name)
        """
        if not self._providers:
            raise RuntimeError("No LLM providers available.")

        provider = self._providers[0]
        try:
            response = await provider.invoke(messages, **kwargs)
            return response, provider.name
        except Exception as e:
            logger.error(f"Groq failed: {e}")
            raise e


# Singleton
_fallback_chain: FallbackChain | None = None


def get_fallback_chain() -> FallbackChain:
    """Get singleton fallback chain."""
    global _fallback_chain
    if _fallback_chain is None:
        _fallback_chain = FallbackChain()
    return _fallback_chain
