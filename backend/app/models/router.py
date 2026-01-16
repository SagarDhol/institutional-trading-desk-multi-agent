"""
Model Router

Intelligent routing of requests to the best available LLM provider.
Currently strictly Groq-based.
"""

from enum import Enum
from typing import Any

import structlog
from langchain_core.messages import BaseMessage
from pydantic import BaseModel

from app.config import get_settings
from app.models.llm_providers import (
    get_groq_provider,
)
from app.utils.exceptions import LLMInvocationError

logger = structlog.get_logger(__name__)


class TaskComplexity(Enum):
    """Task complexity levels for routing decisions."""

    SIMPLE = "simple"
    MEDIUM = "medium"
    COMPLEX = "complex"


class ModelRouter:
    """
    Intelligent model router.

    Routes requests to Groq.
    """

    def __init__(self) -> None:
        self._settings = get_settings()
        self._groq = get_groq_provider()

    def select_provider(self, complexity: TaskComplexity) -> str:
        """
        Select the best available provider for the task.

        Returns:
            Provider name: "groq"
        """
        return "groq"

    async def invoke(
        self,
        messages: list[BaseMessage],
        complexity: TaskComplexity = TaskComplexity.MEDIUM,
        **kwargs: Any,
    ) -> tuple[BaseMessage, str]:
        """
        Invoke Groq.

        Args:
            messages: List of messages
            complexity: Task complexity
            **kwargs: Additional model parameters

        Returns:
            Tuple of (response, provider_name)
        """
        if not self._groq.is_available:
            raise LLMInvocationError("Groq provider is not available and no fallback is configured.")

        logger.debug(
            "Routing request to Groq",
            complexity=complexity.value,
        )

        try:
            response = await self._groq.invoke(messages, **kwargs)
            return response, "groq"
        except Exception as e:
            logger.exception("Groq invocation failed")
            raise LLMInvocationError(f"Groq failed: {e}") from e

    async def invoke_with_structured_output(
        self,
        messages: list[BaseMessage],
        output_schema: type[BaseModel],
        complexity: TaskComplexity = TaskComplexity.MEDIUM,
        **kwargs: Any,
    ) -> tuple[BaseModel, str]:
        """
        Invoke with structured output parsing.

        Args:
            messages: List of messages
            output_schema: Pydantic model for output
            complexity: Task complexity
            **kwargs: Additional model parameters

        Returns:
            Tuple of (parsed_output, provider_name)
        """
        if not self._groq.is_available:
            raise LLMInvocationError("Groq provider is not available.")

        model = self._groq.get_model(**kwargs).with_structured_output(output_schema)
        response = await model.ainvoke(messages)
        return response, "groq"


# Singleton
_router: ModelRouter | None = None


def get_model_router() -> ModelRouter:
    """Get singleton model router."""
    global _router
    if _router is None:
        _router = ModelRouter()
    return _router
