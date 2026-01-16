"""
FastAPI Dependencies

Dependency injection for request handling, providing:
- Settings access
- Logger instances
- Workflow manager access
- Common validation
"""

from typing import Annotated

import structlog
from fastapi import Depends, Header, HTTPException, Path

from app.config import Settings, get_settings

logger = structlog.get_logger(__name__)


def get_config() -> Settings:
    """Get application settings."""
    return get_settings()


SettingsDep = Annotated[Settings, Depends(get_config)]


async def validate_thread_id(
    thread_id: str = Path(..., description="Workflow thread ID"),
) -> str:
    """
    Validate thread ID format.
    
    Args:
        thread_id: Thread ID from path parameter
        
    Returns:
        Validated thread ID
        
    Raises:
        HTTPException: If thread ID is invalid
    """
    if not thread_id or len(thread_id) < 8:
        raise HTTPException(
            status_code=400,
            detail="Invalid thread ID format",
        )
    return thread_id


ThreadIdDep = Annotated[str, Depends(validate_thread_id)]


async def get_request_id(
    x_request_id: str | None = Header(default=None, alias="X-Request-ID"),
) -> str | None:
    """
    Extract request ID from headers for tracing.
    
    Args:
        x_request_id: Request ID header value
        
    Returns:
        Request ID if provided
    """
    return x_request_id


RequestIdDep = Annotated[str | None, Depends(get_request_id)]
