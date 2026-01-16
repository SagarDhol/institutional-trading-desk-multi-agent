"""
FastAPI Routes

All API endpoints for the Institutional Trading Desk.
"""

import uuid
from datetime import UTC, datetime

import structlog
from fastapi import APIRouter, HTTPException, status

from app.api.dependencies import RequestIdDep, SettingsDep, ThreadIdDep
from app.schemas.requests import (
    AnalyzeRequest,
    AnalyzeResponse,
    ApprovalRequest,
    ApprovalResponse,
    DocumentIngestionRequest,
    DocumentIngestionResponse,
    ErrorResponse,
    HealthResponse,
    WorkflowStateResponse,
)
from app.schemas.state import ApprovalStatus, WorkflowStatus

logger = structlog.get_logger(__name__)

router = APIRouter()


# =============================================================================
# Health & Status
# =============================================================================


@router.get(
    "/health",
    response_model=HealthResponse,
    tags=["Health"],
    summary="Health check",
    description="Check the health status of the API and its dependencies",
)
async def health_check(settings: SettingsDep) -> HealthResponse:
    """
    Health check endpoint.
    
    Returns the current health status and availability of external providers.
    """
    return HealthResponse(
        status="healthy",
        version="0.1.0",
        timestamp=datetime.now(UTC),
        providers={
            "groq": settings.has_groq_key(),
            "pinecone": settings.has_pinecone_key(),
        },
    )


# =============================================================================
# Trade Analysis
# =============================================================================


@router.post(
    "/analyze",
    response_model=AnalyzeResponse,
    status_code=status.HTTP_202_ACCEPTED,
    tags=["Trading"],
    summary="Start trade analysis",
    description="Start a new multi-agent trade analysis workflow for a stock symbol",
    responses={
        202: {"description": "Analysis started successfully"},
        400: {"model": ErrorResponse, "description": "Invalid request"},
        500: {"model": ErrorResponse, "description": "Internal server error"},
    },
)
async def start_analysis(
    request: AnalyzeRequest,
    settings: SettingsDep,
    request_id: RequestIdDep,
) -> AnalyzeResponse:
    """
    Start a new trade analysis workflow.
    
    This endpoint initiates the multi-agent analysis pipeline:
    1. Market News Agent analyzes recent news
    2. Technical Analysis Agent evaluates price patterns
    3. Fundamental Analysis Agent reviews financials
    4. Sentiment Analysis Agent gauges market sentiment
    5. Risk Management Agent assesses trade risk
    6. Portfolio Manager produces final recommendation
    7. Human approval is requested before execution
    
    The workflow runs asynchronously. Use the /state endpoint to check progress
    and /approve to provide human approval when requested.
    """
    thread_id = str(uuid.uuid4())
    symbol = request.symbol.upper()
    
    logger.info(
        "Starting trade analysis",
        thread_id=thread_id,
        symbol=symbol,
        request_id=request_id,
    )
    
    # Import here to avoid circular imports
    from app.graph.workflow import run_workflow
    
    try:
        # Start the workflow (runs in background)
        await run_workflow(thread_id, symbol, request.metadata)
        
        return AnalyzeResponse(
            thread_id=thread_id,
            symbol=symbol,
            workflow_status=WorkflowStatus.RUNNING,
            message=f"Analysis started for {symbol}. Use /state/{thread_id} to check progress.",
            started_at=datetime.now(UTC),
        )
    except Exception as e:
        logger.exception("Failed to start analysis", thread_id=thread_id, symbol=symbol)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start analysis: {str(e)}",
        ) from e


@router.get(
    "/state/{thread_id}",
    response_model=WorkflowStateResponse,
    tags=["Trading"],
    summary="Get workflow state",
    description="Retrieve the current state of a trade analysis workflow",
    responses={
        200: {"description": "Workflow state retrieved"},
        404: {"model": ErrorResponse, "description": "Workflow not found"},
    },
)
async def get_workflow_state(
    thread_id: ThreadIdDep,
    settings: SettingsDep,
) -> WorkflowStateResponse:
    """
    Get the current state of a trade analysis workflow.
    
    Returns all agent outputs, current status, and recommendation if available.
    """
    from app.graph.workflow import get_state
    
    try:
        state = await get_state(thread_id)
        
        if state is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Workflow not found: {thread_id}",
            )
        
        agent_outputs = state.get("agent_outputs")
        recommendation = None
        if agent_outputs:
            if hasattr(agent_outputs, "recommendation"):
                recommendation = agent_outputs.recommendation
            elif isinstance(agent_outputs, dict):
                recommendation = agent_outputs.get("recommendation")

        # Serialize messages to dictionaries for Pydantic validation
        raw_messages = state.get("messages", [])
        serialized_messages = []
        for msg in raw_messages:
            if hasattr(msg, "content"):
                serialized_messages.append({
                    "content": msg.content,
                    "type": getattr(msg, "type", "ai"),
                    "role": "assistant" if getattr(msg, "type", "") == "ai" else "user",
                    "additional_kwargs": getattr(msg, "additional_kwargs", {})
                })
            elif isinstance(msg, dict):
                serialized_messages.append(msg)

        return WorkflowStateResponse(
            thread_id=state["thread_id"],
            symbol=state.get("stock_symbol", "UNKNOWN"),
            workflow_status=state["workflow_status"],
            approval_status=state["approval_status"],
            current_node=state["current_node"],
            agent_outputs=agent_outputs,
            recommendation=recommendation,
            messages=serialized_messages,
            retry_count=state["retry_count"],
            error_message=state.get("error_message"),
            started_at=datetime.fromisoformat(state["started_at"]),
            updated_at=datetime.fromisoformat(state["updated_at"]),
            metadata=state.get("metadata", {}),
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to get workflow state", thread_id=thread_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve state: {str(e)}",
        ) from e


@router.post(
    "/approve/{thread_id}",
    response_model=ApprovalResponse,
    tags=["Trading"],
    summary="Approve or reject trade",
    description="Provide human approval decision for a pending trade recommendation",
    responses={
        200: {"description": "Approval processed"},
        400: {"model": ErrorResponse, "description": "Invalid approval request"},
        404: {"model": ErrorResponse, "description": "Workflow not found"},
        409: {"model": ErrorResponse, "description": "Workflow not awaiting approval"},
    },
)
async def approve_trade(
    thread_id: ThreadIdDep,
    request: ApprovalRequest,
    settings: SettingsDep,
) -> ApprovalResponse:
    """
    Process human approval for a trade recommendation.
    
    This endpoint handles the human-in-the-loop approval flow:
    - approved: Proceed with the trade as recommended
    - rejected: Cancel the trade
    - modified: Update the trade parameters and proceed
    """
    from app.graph.workflow import get_state, resume_with_approval
    
    try:
        state = await get_state(thread_id)
        
        if state is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Workflow not found: {thread_id}",
            )
        
        if state["workflow_status"] != WorkflowStatus.AWAITING_APPROVAL:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Workflow is not awaiting approval. Current status: {state['workflow_status']}",
            )
        
        # Validate modified request
        if request.decision == ApprovalStatus.MODIFIED:
            if request.modified_action is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="modified_action is required when decision is 'modified'",
                )
        
        # Resume workflow with approval
        updated_state = await resume_with_approval(
            thread_id=thread_id,
            decision=request.decision,
            notes=request.notes,
            approved_by=request.approved_by,
            modified_action=request.modified_action,
            modified_position_size=request.modified_position_size,
        )
        
        return ApprovalResponse(
            thread_id=thread_id,
            symbol=updated_state["stock_symbol"],
            approval_status=request.decision,
            workflow_status=updated_state["workflow_status"],
            message=f"Trade {request.decision.value} by {request.approved_by}",
            recommendation=updated_state["agent_outputs"].recommendation,
            approved_by=request.approved_by,
            approved_at=datetime.now(UTC),
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to process approval", thread_id=thread_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process approval: {str(e)}",
        ) from e


# =============================================================================
# Document Ingestion
# =============================================================================


@router.post(
    "/ingest",
    response_model=DocumentIngestionResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["RAG"],
    summary="Ingest document",
    description="Ingest a document into the RAG pipeline for retrieval",
    responses={
        201: {"description": "Document ingested successfully"},
        400: {"model": ErrorResponse, "description": "Invalid document"},
        500: {"model": ErrorResponse, "description": "Ingestion failed"},
    },
)
async def ingest_document(
    request: DocumentIngestionRequest,
    settings: SettingsDep,
) -> DocumentIngestionResponse:
    """
    Ingest a document into the RAG pipeline.
    
    Documents are chunked, embedded, and stored in Pinecone for retrieval
    by the analysis agents.
    """
    from app.rag.ingestion import ingest_text
    
    try:
        document_id = str(uuid.uuid4())
        
        chunks_created = await ingest_text(
            document_id=document_id,
            content=request.content,
            document_type=request.document_type,
            symbol=request.symbol,
            source=request.source,
            metadata=request.metadata,
        )
        
        return DocumentIngestionResponse(
            success=True,
            document_id=document_id,
            chunks_created=chunks_created,
            message=f"Document ingested successfully with {chunks_created} chunks",
        )
    except Exception as e:
        logger.exception("Failed to ingest document")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to ingest document: {str(e)}",
        ) from e
