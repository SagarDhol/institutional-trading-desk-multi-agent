"""
Retry Utilities

Production-grade retry logic with:
- Exponential backoff
- Bounded attempts
- Configurable exceptions
- Async support
"""

import asyncio
from collections.abc import Callable, Coroutine
from functools import wraps
from typing import Any, ParamSpec, TypeVar

import structlog
from tenacity import (
    AsyncRetrying,
    RetryError,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.config import get_settings

logger = structlog.get_logger(__name__)

P = ParamSpec("P")
T = TypeVar("T")


class RetryExhaustedError(Exception):
    """Raised when all retry attempts have been exhausted."""

    def __init__(self, message: str, last_exception: Exception | None = None):
        super().__init__(message)
        self.last_exception = last_exception


async def retry_async(
    func: Callable[P, Coroutine[Any, Any, T]],
    *args: P.args,
    **kwargs: P.kwargs,
) -> T:
    """
    Execute an async function with retry logic.
    
    Uses settings from configuration for retry parameters.
    Suitable for LLM calls, API requests, and other fallible operations.
    
    Args:
        func: Async function to execute
        *args: Positional arguments for the function
        **kwargs: Keyword arguments for the function
        
    Returns:
        Result of the function call
        
    Raises:
        RetryExhaustedError: If all retry attempts fail
    """
    settings = get_settings()
    
    try:
        async for attempt in AsyncRetrying(
            stop=stop_after_attempt(settings.reliability.max_retries),
            wait=wait_exponential(
                multiplier=settings.reliability.retry_delay_seconds,
                exp_base=settings.reliability.retry_exponential_base,
            ),
            retry=retry_if_exception_type(Exception),
            reraise=True,
        ):
            with attempt:
                logger.debug(
                    "Retry attempt",
                    attempt_number=attempt.retry_state.attempt_number,
                    function=func.__name__,
                )
                return await func(*args, **kwargs)
    except RetryError as e:
        logger.error(
            "All retry attempts exhausted",
            function=func.__name__,
            attempts=settings.reliability.max_retries,
            last_error=str(e.last_attempt.exception()) if e.last_attempt.exception() else None,
        )
        raise RetryExhaustedError(
            f"Failed after {settings.reliability.max_retries} attempts: {func.__name__}",
            last_exception=e.last_attempt.exception() if e.last_attempt.exception() else None,
        ) from e
    
    # This should never be reached, but satisfies type checker
    raise RetryExhaustedError(f"Unexpected retry failure: {func.__name__}")


def with_retry(
    max_attempts: int | None = None,
    delay: float | None = None,
    exceptions: tuple[type[Exception], ...] = (Exception,),
) -> Callable[[Callable[P, Coroutine[Any, Any, T]]], Callable[P, Coroutine[Any, Any, T]]]:
    """
    Decorator for async functions that should be retried on failure.
    
    Args:
        max_attempts: Maximum retry attempts (default from settings)
        delay: Initial delay between retries (default from settings)
        exceptions: Tuple of exception types to retry on
        
    Returns:
        Decorated function with retry logic
        
    Example:
        @with_retry(max_attempts=3, exceptions=(APIError,))
        async def call_api():
            ...
    """
    def decorator(
        func: Callable[P, Coroutine[Any, Any, T]]
    ) -> Callable[P, Coroutine[Any, Any, T]]:
        @wraps(func)
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            settings = get_settings()
            attempts = max_attempts or settings.reliability.max_retries
            initial_delay = delay or settings.reliability.retry_delay_seconds
            
            last_exception: Exception | None = None
            
            for attempt in range(1, attempts + 1):
                try:
                    return await func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    if attempt < attempts:
                        wait_time = initial_delay * (
                            settings.reliability.retry_exponential_base ** (attempt - 1)
                        )
                        logger.warning(
                            "Retrying after error",
                            function=func.__name__,
                            attempt=attempt,
                            max_attempts=attempts,
                            wait_seconds=wait_time,
                            error=str(e),
                        )
                        await asyncio.sleep(wait_time)
                    else:
                        logger.error(
                            "All retry attempts exhausted",
                            function=func.__name__,
                            attempts=attempts,
                            error=str(e),
                        )
            
            raise RetryExhaustedError(
                f"Failed after {attempts} attempts: {func.__name__}",
                last_exception=last_exception,
            )
        
        return wrapper
    return decorator
