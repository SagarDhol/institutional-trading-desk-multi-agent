"""
Institutional Trading Desk - FastAPI Application Entry Point

This module provides the main FastAPI application factory with proper
lifespan management, middleware configuration, and error handling.
"""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

import structlog
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import ORJSONResponse

from app.api.routes import router
from app.config import get_settings
from app.utils.logging import setup_logging

# Initialize structured logging
logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Application lifespan manager.
    
    Handles startup and shutdown events for:
    - Logging initialization
    - LLM provider connections
    - Vector database connections
    - Checkpoint storage initialization
    """
    settings = get_settings()
    
    # Startup
    setup_logging(settings.log_level)
    logger.info(
        "Starting Institutional Trading Desk",
        version="0.1.0",
        debug=settings.debug,
        log_level=settings.log_level,
    )
    
    # Log provider status
    logger.info(
        "LLM Provider Status",
        groq_configured=settings.has_groq_key(),
        pinecone_configured=settings.has_pinecone_key(),
    )
    
    yield
    
    # Shutdown
    logger.info("Shutting down Institutional Trading Desk")


def create_app() -> FastAPI:
    """
    FastAPI application factory.
    
    Creates and configures the FastAPI application with:
    - CORS middleware
    - Exception handlers
    - API routes
    - OpenAPI documentation
    """
    settings = get_settings()
    
    app = FastAPI(
        title="Institutional Trading Desk",
        description=(
            "Production-grade Multi-Agent Trading System powered by LangGraph. "
            "Analyzes stocks using multiple AI agents (News, Technical, Fundamental, "
            "Sentiment, Risk) and provides trade recommendations with human approval."
        ),
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        default_response_class=ORJSONResponse,
        lifespan=lifespan,
    )
    
    # CORS Middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Global exception handler
    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception) -> ORJSONResponse:
        """
        Global exception handler for unhandled errors.
        
        Logs the error with request context and returns a safe error response.
        """
        logger.exception(
            "Unhandled exception",
            path=request.url.path,
            method=request.method,
            error=str(exc),
        )
        return ORJSONResponse(
            status_code=500,
            content={
                "error": "Internal server error",
                "detail": str(exc) if settings.debug else "An unexpected error occurred",
            },
        )
    
    # Include API routes
    app.include_router(router)
    
    return app


# Create the application instance
app = create_app()


if __name__ == "__main__":
    import uvicorn
    
    settings = get_settings()
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
    )
