"""
API Endpoint Tests

Tests for FastAPI endpoints using TestClient.
"""

from datetime import datetime
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.state import (
    AgentOutputs,
    ApprovalStatus,
    ConfidenceScore,
    TradeAction,
    TradeRecommendation,
    WorkflowStatus,
)


@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


class TestHealthEndpoint:
    """Tests for /health endpoint."""
    
    def test_health_check_returns_200(self, client):
        """Health check should return 200."""
        response = client.get("/health")
        assert response.status_code == 200
    
    def test_health_check_returns_status(self, client):
        """Health check should return status field."""
        response = client.get("/health")
        data = response.json()
        assert data["status"] == "healthy"
    
    def test_health_check_returns_version(self, client):
        """Health check should return version."""
        response = client.get("/health")
        data = response.json()
        assert "version" in data
    
    def test_health_check_returns_providers(self, client):
        """Health check should return provider status."""
        response = client.get("/health")
        data = response.json()
        assert "providers" in data
        assert "groq" in data["providers"]
        assert "pinecone" in data["providers"]


class TestAnalyzeEndpoint:
    """Tests for /analyze endpoint."""
    
    @patch("app.api.routes.run_workflow")
    def test_analyze_returns_202(self, mock_workflow, client):
        """Analyze should return 202 Accepted."""
        mock_workflow.return_value = AsyncMock()
        
        response = client.post(
            "/analyze",
            json={"symbol": "AAPL"}
        )
        assert response.status_code == 202
    
    @patch("app.api.routes.run_workflow")
    def test_analyze_returns_thread_id(self, mock_workflow, client):
        """Analyze should return thread_id."""
        mock_workflow.return_value = AsyncMock()
        
        response = client.post(
            "/analyze",
            json={"symbol": "AAPL"}
        )
        data = response.json()
        assert "thread_id" in data
        assert len(data["thread_id"]) > 0
    
    @patch("app.api.routes.run_workflow")
    def test_analyze_normalizes_symbol(self, mock_workflow, client):
        """Analyze should uppercase symbol."""
        mock_workflow.return_value = AsyncMock()
        
        response = client.post(
            "/analyze",
            json={"symbol": "aapl"}
        )
        data = response.json()
        assert data["symbol"] == "AAPL"
    
    def test_analyze_requires_symbol(self, client):
        """Analyze should require symbol."""
        response = client.post(
            "/analyze",
            json={}
        )
        assert response.status_code == 422
    
    def test_analyze_validates_symbol_length(self, client):
        """Analyze should validate symbol length."""
        response = client.post(
            "/analyze",
            json={"symbol": ""}
        )
        assert response.status_code == 422


class TestStateEndpoint:
    """Tests for /state/{thread_id} endpoint."""
    
    @patch("app.api.routes.get_state")
    def test_state_returns_404_for_unknown(self, mock_get_state, client):
        """State should return 404 for unknown thread."""
        mock_get_state.return_value = None
        
        response = client.get("/state/unknown-thread-id")
        assert response.status_code == 404
    
    @patch("app.api.routes.get_state")
    def test_state_returns_workflow_state(self, mock_get_state, client):
        """State should return workflow state."""
        mock_get_state.return_value = {
            "thread_id": "test-thread",
            "stock_symbol": "AAPL",
            "workflow_status": WorkflowStatus.RUNNING,
            "approval_status": ApprovalStatus.PENDING,
            "current_node": "news_analysis",
            "agent_outputs": AgentOutputs(),
            "retry_count": 0,
            "error_message": None,
            "started_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat(),
            "metadata": {},
        }
        
        response = client.get("/state/test-thread")
        assert response.status_code == 200
        data = response.json()
        assert data["thread_id"] == "test-thread"
        assert data["symbol"] == "AAPL"


class TestApproveEndpoint:
    """Tests for /approve/{thread_id} endpoint."""
    
    @patch("app.api.routes.get_state")
    def test_approve_returns_404_for_unknown(self, mock_get_state, client):
        """Approve should return 404 for unknown thread."""
        mock_get_state.return_value = None
        
        response = client.post(
            "/approve/unknown-thread",
            json={
                "decision": "approved",
                "approved_by": "tester",
            }
        )
        assert response.status_code == 404
    
    @patch("app.api.routes.get_state")
    def test_approve_returns_409_if_not_awaiting(self, mock_get_state, client):
        """Approve should return 409 if not awaiting approval."""
        mock_get_state.return_value = {
            "thread_id": "test-thread",
            "workflow_status": WorkflowStatus.RUNNING,
        }
        
        response = client.post(
            "/approve/test-thread",
            json={
                "decision": "approved",
                "approved_by": "tester",
            }
        )
        assert response.status_code == 409
    
    def test_approve_requires_approved_by(self, client):
        """Approve should require approved_by field."""
        response = client.post(
            "/approve/test-thread",
            json={
                "decision": "approved",
            }
        )
        assert response.status_code == 422
    
    def test_approve_validates_decision(self, client):
        """Approve should validate decision enum."""
        response = client.post(
            "/approve/test-thread",
            json={
                "decision": "invalid",
                "approved_by": "tester",
            }
        )
        assert response.status_code == 422


class TestIngestEndpoint:
    """Tests for /ingest endpoint."""
    
    @patch("app.api.routes.ingest_text")
    def test_ingest_returns_201(self, mock_ingest, client):
        """Ingest should return 201 Created."""
        mock_ingest.return_value = 5
        
        response = client.post(
            "/ingest",
            json={
                "document_type": "news",
                "content": "This is test content for ingestion.",
                "source": "test",
            }
        )
        assert response.status_code == 201
    
    @patch("app.api.routes.ingest_text")
    def test_ingest_returns_chunk_count(self, mock_ingest, client):
        """Ingest should return chunk count."""
        mock_ingest.return_value = 5
        
        response = client.post(
            "/ingest",
            json={
                "document_type": "news",
                "content": "This is test content for ingestion.",
                "source": "test",
            }
        )
        data = response.json()
        assert data["chunks_created"] == 5
    
    def test_ingest_requires_content(self, client):
        """Ingest should require content."""
        response = client.post(
            "/ingest",
            json={
                "document_type": "news",
                "source": "test",
            }
        )
        assert response.status_code == 422
    
    def test_ingest_validates_content_length(self, client):
        """Ingest should validate minimum content length."""
        response = client.post(
            "/ingest",
            json={
                "document_type": "news",
                "content": "short",
                "source": "test",
            }
        )
        assert response.status_code == 422
