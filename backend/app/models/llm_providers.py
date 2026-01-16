"""
LLM Provider Implementations

Supports multiple LLM backends:
- Groq: Primary for fast inference
"""

from abc import ABC, abstractmethod
from typing import Any

import structlog
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage
from langchain_groq import ChatGroq

from app.config import get_settings
from app.utils.exceptions import LLMInvocationError
from app.utils.retry import with_retry

logger = structlog.get_logger(__name__)


class LLMProvider(ABC):
    """Abstract base class for LLM providers."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Provider name for logging."""
        ...

    @property
    @abstractmethod
    def is_available(self) -> bool:
        """Check if provider is configured and available."""
        ...

    @abstractmethod
    def get_model(self, **kwargs: Any) -> BaseChatModel:
        """Get the LangChain chat model instance."""
        ...

    @with_retry(exceptions=(Exception,))
    async def invoke(
        self,
        messages: list[BaseMessage],
        **kwargs: Any,
    ) -> BaseMessage:
        """
        Invoke the LLM with retry logic.

        Args:
            messages: List of messages
            **kwargs: Additional model parameters

        Returns:
            Model response
        """
        try:
            model = self.get_model(**kwargs)
            response = await model.ainvoke(messages)
            return response
        except Exception as e:
            logger.exception(f"{self.name} invocation failed")
            raise LLMInvocationError(f"{self.name} failed: {e}") from e


class GroqProvider(LLMProvider):
    """
    Groq LLM Provider.

    Primary provider for fast inference using Groq's LPU.
    """

    def __init__(self) -> None:
        self._settings = get_settings()
        self._model: ChatGroq | None = None

    @property
    def name(self) -> str:
        return "groq"

    @property
    def is_available(self) -> bool:
        return self._settings.has_groq_key()

    def get_model(self, **kwargs: Any) -> ChatGroq:
        if self._model is None:
            self._model = ChatGroq(
                api_key=self._settings.llm.groq_api_key.get_secret_value(),
                model=kwargs.pop("model", self._settings.llm.fallback_model),
                temperature=kwargs.pop("temperature", 0.7),
                max_tokens=kwargs.pop("max_tokens", 4096),
                **kwargs,
            )
        return self._model


# Singleton instances
_groq_provider: GroqProvider | None = None


def get_groq_provider() -> GroqProvider:
    """Get singleton Groq provider."""
    global _groq_provider
    if _groq_provider is None:
        _groq_provider = GroqProvider()
    return _groq_provider
