"""
API Request and Response Schemas

Pydantic models for API request validation and response serialization.
"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.schemas.state import (
    AgentOutputs,
    ApprovalStatus,
    TradeAction,
    TradeRecommendation,
    WorkflowStatus,
)


# =============================================================================
# Request Schemas
# =============================================================================


class AnalyzeRequest(BaseModel):
    """Request to start a new trade analysis workflow."""
    
    symbol: str = Field(
        min_length=1,
        max_length=10,
        description="Stock ticker symbol (e.g., AAPL, GOOGL)",
        examples=["AAPL", "MSFT", "GOOGL"],
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Optional metadata to attach to the workflow",
    )

    class Config:
        json_schema_extra = {
            "example": {
                "symbol": "AAPL",
                "metadata": {"source": "user_request", "priority": "high"},
            }
        }


class ApprovalRequest(BaseModel):
    """Request to approve, reject, or modify a trade recommendation."""
    
    decision: ApprovalStatus = Field(
        description="Approval decision: approved, rejected, or modified"
    )
    notes: str | None = Field(
        default=None,
        max_length=1000,
        description="Optional notes explaining the decision",
    )
    modified_action: TradeAction | None = Field(
        default=None,
        description="Modified trade action (required if decision is 'modified')",
    )
    modified_position_size: float | None = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Modified position size as fraction of portfolio",
    )
    approved_by: str = Field(
        min_length=1,
        max_length=100,
        description="Name/ID of the person approving",
    )

    class Config:
        json_schema_extra = {
            "example": {
                "decision": "approved",
                "notes": "Looks good, proceed with trade",
                "approved_by": "john.trader",
            }
        }


class DocumentIngestionRequest(BaseModel):
    """Request to ingest documents into the RAG pipeline."""
    
    document_type: str = Field(
        description="Type of document: earnings, 10k, 10q, news, research"
    )
    symbol: str | None = Field(
        default=None,
        description="Associated stock symbol if applicable",
    )
    content: str = Field(
        min_length=10,
        description="Document content to ingest",
    )
    source: str = Field(
        description="Source of the document",
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata for the document",
    )


# =============================================================================
# Response Schemas
# =============================================================================


class HealthResponse(BaseModel):
    """Health check response."""
    
    status: str = Field(default="healthy")
    version: str
    timestamp: datetime
    providers: dict[str, bool] = Field(
        description="Status of external providers (LLM, Vector DB)"
    )


class AnalyzeResponse(BaseModel):
    """Response when starting a new analysis workflow."""
    
    thread_id: str = Field(description="Unique workflow identifier")
    symbol: str = Field(description="Stock symbol being analyzed")
    workflow_status: WorkflowStatus = Field(description="Current workflow status")
    message: str = Field(description="Human-readable status message")
    started_at: datetime


class WorkflowStateResponse(BaseModel):
    """Response containing current workflow state."""
    
    thread_id: str
    symbol: str
    workflow_status: WorkflowStatus
    approval_status: ApprovalStatus
    current_node: str
    agent_outputs: AgentOutputs
    recommendation: TradeRecommendation | None
    messages: list[dict[str, Any]]
    retry_count: int
    error_message: str | None
    started_at: datetime
    updated_at: datetime
    metadata: dict[str, Any]


class ApprovalResponse(BaseModel):
    """Response after processing an approval decision."""
    
    thread_id: str
    symbol: str
    approval_status: ApprovalStatus
    workflow_status: WorkflowStatus
    message: str
    recommendation: TradeRecommendation | None = None
    approved_by: str
    approved_at: datetime


class DocumentIngestionResponse(BaseModel):
    """Response after document ingestion."""
    
    success: bool
    document_id: str
    chunks_created: int
    message: str


class ErrorResponse(BaseModel):
    """Standard error response."""
    
    error: str = Field(description="Error type")
    detail: str = Field(description="Detailed error message")
    thread_id: str | None = Field(default=None, description="Related thread ID if applicable")
