"""
Tests for Q&A API endpoints
"""
import pytest
from unittest.mock import MagicMock, AsyncMock, patch
from fastapi.testclient import TestClient
from datetime import datetime

from backend.app.main import create_app
from backend.app.schemas.qa import (
    QARequest, QAResponse, QAHistoryResponse, QAHistoryListResponse,
    QATestRequest, QATestResponse, QAHistoryUpdate
)


class TestQARouter:
    """Test cases for Q&A API endpoints"""
    
    @pytest.fixture
    def client(self):
        """Create test client"""
        app = create_app()
        return TestClient(app)
    
    @pytest.fixture
    def mock_qa_service(self):
        """Create mock Q&A service"""
        return MagicMock()
    
    @pytest.fixture
    def sample_qa_response(self):
        """Create sample Q&A response"""
        return QAResponse(
            question="What is this paper about?",
            answer="This paper discusses machine learning techniques.",
            paper_id=1,
            paper_title="Test Paper",
            processing_time=1.5,
            qa_history_id=1
        )
    
    @pytest.fixture
    def sample_qa_history(self):
        """Create sample Q&A history response"""
        return QAHistoryResponse(
            id=1,
            paper_id=1,
            question="What is this paper about?",
            answer="This paper discusses machine learning techniques.",
            created_at=datetime.now(),
            updated_at=datetime.now(),
            question_preview="What is this paper about?",
            answer_preview="This paper discusses machine learning techniques."
        )
    
    def test_ask_question_success(self, client, mock_qa_service, sample_qa_response):
        """Test successful Q&A request"""
        with patch('backend.app.routers.qa.get_qa_service', return_value=mock_qa_service):
            mock_qa_service.ask_question = AsyncMock(return_value=sample_qa_response)
            
            request_data = {
                "paper_id": 1,
                "question": "What is this paper about?"
            }
            
            response = client.post("/api/qa/ask", json=request_data)
            
            assert response.status_code == 200
            data = response.json()
            assert data["question"] == "What is this paper about?"
            assert data["answer"] == "This paper discusses machine learning techniques."
            assert data["paper_id"] == 1
            assert data["qa_history_id"] == 1
    
    def test_ask_question_failed(self, client, mock_qa_service):
        """Test Q&A request failure"""
        with patch('backend.app.routers.qa.get_qa_service', return_value=mock_qa_service):
            mock_qa_service.ask_question = AsyncMock(return_value=None)
            
            request_data = {
                "paper_id": 1,
                "question": "What is this paper about?"
            }
            
            response = client.post("/api/qa/ask", json=request_data)
            
            assert response.status_code == 400
            assert "Failed to process Q&A request" in response.json()["detail"]
    
    def test_ask_question_invalid_data(self, client):
        """Test Q&A request with invalid data"""
        request_data = {
            "paper_id": 0,  # Invalid paper ID
            "question": ""  # Empty question
        }
        
        response = client.post("/api/qa/ask", json=request_data)
        
        assert response.status_code == 422  # Validation error
    
    def test_ask_question_server_error(self, client, mock_qa_service):
        """Test Q&A request with server error"""
        with patch('backend.app.routers.qa.get_qa_service', return_value=mock_qa_service):
            mock_qa_service.ask_question = AsyncMock(side_effect=Exception("Server error"))
            
            request_data = {
                "paper_id": 1,
                "question": "What is this paper about?"
            }
            
            response = client.post("/api/qa/ask", json=request_data)
            
            assert response.status_code == 500
            assert "Internal server error" in response.json()["detail"]
    
    def test_test_llm_connection_success(self, client, mock_qa_service):
        """Test successful LLM connection test"""
        test_response = QATestResponse(
            success=True,
            response_text="Hello! I'm working correctly.",
            response_time=0.5,
            llm_model="test-model"
        )
        
        with patch('backend.app.routers.qa.get_qa_service', return_value=mock_qa_service):
            mock_qa_service.test_llm_connection = AsyncMock(return_value=test_response)
            
            response = client.post("/api/qa/test")
            
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert data["response_text"] == "Hello! I'm working correctly."
            assert data["llm_model"] == "test-model"
    
    def test_test_llm_connection_failed(self, client, mock_qa_service):
        """Test failed LLM connection test"""
        test_response = QATestResponse(
            success=False,
            error_message="Cannot connect to LM Studio",
            response_time=1.0
        )
        
        with patch('backend.app.routers.qa.get_qa_service', return_value=mock_qa_service):
            mock_qa_service.test_llm_connection = AsyncMock(return_value=test_response)
            
            response = client.post("/api/qa/test")
            
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is False
            assert "Cannot connect to LM Studio" in data["error_message"]
    
    def test_test_llm_connection_with_custom_question(self, client, mock_qa_service):
        """Test LLM connection test with custom question"""
        test_response = QATestResponse(
            success=True,
            response_text="Custom response",
            response_time=0.3
        )
        
        with patch('backend.app.routers.qa.get_qa_service', return_value=mock_qa_service):
            mock_qa_service.test_llm_connection = AsyncMock(return_value=test_response)
            
            request_data = {
                "test_question": "Custom test question"
            }
            
            response = client.post("/api/qa/test", json=request_data)
            
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert data["response_text"] == "Custom response"
    
    def test_get_qa_history(self, client, mock_qa_service, sample_qa_history):
        """Test getting Q&A history"""
        history_response = QAHistoryListResponse(
            histories=[sample_qa_history],
            total_count=1,
            paper_id=None
        )
        
        with patch('backend.app.routers.qa.get_qa_service', return_value=mock_qa_service):
            mock_qa_service.get_history.return_value = history_response
            
            response = client.get("/api/qa/history")
            
            assert response.status_code == 200
            data = response.json()
            assert data["total_count"] == 1
            assert len(data["histories"]) == 1
            assert data["histories"][0]["id"] == 1
    
    def test_get_qa_history_with_filters(self, client, mock_qa_service, sample_qa_history):
        """Test getting Q&A history with filters"""
        history_response = QAHistoryListResponse(
            histories=[sample_qa_history],
            total_count=1,
            paper_id=1
        )
        
        with patch('backend.app.routers.qa.get_qa_service', return_value=mock_qa_service):
            mock_qa_service.get_history.return_value = history_response
            
            response = client.get("/api/qa/history?paper_id=1&limit=10&offset=0")
            
            assert response.status_code == 200
            data = response.json()
            assert data["paper_id"] == 1
            mock_qa_service.get_history.assert_called_once_with(paper_id=1, limit=10, offset=0)
    
    def test_get_qa_history_limit_exceeded(self, client, mock_qa_service):
        """Test getting Q&A history with limit exceeded"""
        with patch('backend.app.routers.qa.get_qa_service', return_value=mock_qa_service):
            response = client.get("/api/qa/history?limit=200")  # Exceeds max limit of 100
            
            # Should cap the limit to 100
            mock_qa_service.get_history.assert_called_once_with(paper_id=None, limit=100, offset=0)
    
    def test_get_qa_history_by_id_success(self, client, mock_qa_service, sample_qa_history):
        """Test getting specific Q&A history entry"""
        with patch('backend.app.routers.qa.get_qa_service', return_value=mock_qa_service):
            mock_qa_service.get_history_by_id.return_value = sample_qa_history
            
            response = client.get("/api/qa/history/1")
            
            assert response.status_code == 200
            data = response.json()
            assert data["id"] == 1
            assert data["question"] == "What is this paper about?"
    
    def test_get_qa_history_by_id_not_found(self, client, mock_qa_service):
        """Test getting Q&A history entry that doesn't exist"""
        with patch('backend.app.routers.qa.get_qa_service', return_value=mock_qa_service):
            mock_qa_service.get_history_by_id.return_value = None
            
            response = client.get("/api/qa/history/999")
            
            assert response.status_code == 404
            assert "not found" in response.json()["detail"]
    
    def test_update_qa_history_success(self, client, mock_qa_service, sample_qa_history):
        """Test updating Q&A history entry"""
        with patch('backend.app.routers.qa.get_qa_service', return_value=mock_qa_service):
            mock_qa_service.update_history.return_value = sample_qa_history
            
            update_data = {
                "answer": "Updated answer"
            }
            
            response = client.put("/api/qa/history/1", json=update_data)
            
            assert response.status_code == 200
            data = response.json()
            assert data["id"] == 1
    
    def test_update_qa_history_not_found(self, client, mock_qa_service):
        """Test updating Q&A history entry that doesn't exist"""
        with patch('backend.app.routers.qa.get_qa_service', return_value=mock_qa_service):
            mock_qa_service.update_history.return_value = None
            
            update_data = {
                "answer": "Updated answer"
            }
            
            response = client.put("/api/qa/history/999", json=update_data)
            
            assert response.status_code == 404
            assert "not found" in response.json()["detail"]
    
    def test_delete_qa_history_success(self, client, mock_qa_service):
        """Test deleting Q&A history entry"""
        with patch('backend.app.routers.qa.get_qa_service', return_value=mock_qa_service):
            mock_qa_service.delete_history.return_value = True
            
            response = client.delete("/api/qa/history/1")
            
            assert response.status_code == 200
            data = response.json()
            assert "deleted successfully" in data["message"]
    
    def test_delete_qa_history_not_found(self, client, mock_qa_service):
        """Test deleting Q&A history entry that doesn't exist"""
        with patch('backend.app.routers.qa.get_qa_service', return_value=mock_qa_service):
            mock_qa_service.delete_history.return_value = False
            
            response = client.delete("/api/qa/history/999")
            
            assert response.status_code == 404
            assert "not found" in response.json()["detail"]
    
    def test_get_paper_qa_history(self, client, mock_qa_service, sample_qa_history):
        """Test getting Q&A history for a specific paper"""
        with patch('backend.app.routers.qa.get_qa_service', return_value=mock_qa_service):
            mock_qa_service.get_paper_history.return_value = [sample_qa_history]
            
            response = client.get("/api/qa/papers/1/history")
            
            assert response.status_code == 200
            data = response.json()
            assert len(data) == 1
            assert data[0]["paper_id"] == 1
    
    def test_get_available_models(self, client, mock_qa_service):
        """Test getting available LLM models"""
        with patch('backend.app.routers.qa.get_qa_service', return_value=mock_qa_service):
            mock_qa_service.get_available_models = AsyncMock(return_value=["model1", "model2"])
            
            response = client.get("/api/qa/models")
            
            assert response.status_code == 200
            data = response.json()
            assert data == ["model1", "model2"]
    
    def test_get_available_models_empty(self, client, mock_qa_service):
        """Test getting available models when none available"""
        with patch('backend.app.routers.qa.get_qa_service', return_value=mock_qa_service):
            mock_qa_service.get_available_models = AsyncMock(return_value=[])
            
            response = client.get("/api/qa/models")
            
            assert response.status_code == 200
            data = response.json()
            assert data == []


if __name__ == "__main__":
    pytest.main([__file__])