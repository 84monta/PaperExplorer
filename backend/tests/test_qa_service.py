"""
Tests for Q&A Service
"""
import pytest
from unittest.mock import MagicMock, AsyncMock, patch
from pathlib import Path
import tempfile
from datetime import datetime

from backend.app.services.qa_service import QAService
from backend.app.schemas.qa import QARequest, QAHistoryCreate, QAHistoryUpdate, QATestRequest
from backend.app.models.paper import Paper
from backend.app.models.qa_history import QAHistory


class TestQAService:
    """Test cases for Q&A Service"""
    
    @pytest.fixture
    def mock_db(self):
        """Create mock database session"""
        return MagicMock()
    
    @pytest.fixture
    def mock_paper(self):
        """Create mock paper"""
        paper = MagicMock(spec=Paper)
        paper.id = 1
        paper.title = "Test Paper"
        paper.pdf_path = "/test/path/paper.pdf"
        return paper
    
    @pytest.fixture
    def mock_qa_history(self):
        """Create mock Q&A history"""
        qa = MagicMock(spec=QAHistory)
        qa.id = 1
        qa.paper_id = 1
        qa.question = "What is this paper about?"
        qa.answer = "This paper is about machine learning."
        qa.created_at = datetime.now()
        qa.updated_at = datetime.now()
        qa.question_preview = "What is this paper about?"
        qa.answer_preview = "This paper is about machine learning."
        return qa
    
    @pytest.fixture
    def qa_service(self, mock_db):
        """Create Q&A service instance for testing"""
        with patch('backend.app.services.qa_service.QARepository'), \
             patch('backend.app.services.qa_service.PaperRepository'), \
             patch('backend.app.services.qa_service.get_llm_service'), \
             patch('backend.app.services.qa_service.get_pdf_service'):
            
            service = QAService(mock_db)
            return service
    
    @pytest.mark.asyncio
    async def test_ask_question_success(self, qa_service, mock_paper, mock_qa_history):
        """Test successful Q&A processing"""
        # Setup mocks
        qa_service.paper_repository.get_by_id.return_value = mock_paper
        qa_service.pdf_service.extract_text.return_value = "Test paper content"
        qa_service.llm_service.ask_about_paper = AsyncMock(return_value="Test answer")
        qa_service.qa_repository.create.return_value = mock_qa_history
        
        # Mock Path.exists
        with patch('pathlib.Path.exists', return_value=True):
            # Create request
            request = QARequest(paper_id=1, question="What is this about?")
            
            # Process request
            response = await qa_service.ask_question(request)
            
            # Verify response
            assert response is not None
            assert response.question == "What is this about?"
            assert response.answer == "Test answer"
            assert response.paper_id == 1
            assert response.paper_title == "Test Paper"
            assert response.qa_history_id == 1
            assert response.processing_time > 0
    
    @pytest.mark.asyncio
    async def test_ask_question_paper_not_found(self, qa_service):
        """Test Q&A processing when paper not found"""
        qa_service.paper_repository.get_by_id.return_value = None
        
        request = QARequest(paper_id=999, question="What is this about?")
        response = await qa_service.ask_question(request)
        
        assert response is None
    
    @pytest.mark.asyncio
    async def test_ask_question_pdf_not_found(self, qa_service, mock_paper):
        """Test Q&A processing when PDF not found"""
        mock_paper.pdf_path = None
        qa_service.paper_repository.get_by_id.return_value = mock_paper
        
        request = QARequest(paper_id=1, question="What is this about?")
        response = await qa_service.ask_question(request)
        
        assert response is None
    
    @pytest.mark.asyncio
    async def test_ask_question_pdf_extraction_failed(self, qa_service, mock_paper):
        """Test Q&A processing when PDF extraction fails"""
        qa_service.paper_repository.get_by_id.return_value = mock_paper
        qa_service.pdf_service.extract_text.return_value = None
        
        with patch('pathlib.Path.exists', return_value=True):
            request = QARequest(paper_id=1, question="What is this about?")
            response = await qa_service.ask_question(request)
            
            assert response is None
    
    @pytest.mark.asyncio
    async def test_ask_question_llm_failed(self, qa_service, mock_paper):
        """Test Q&A processing when LLM fails"""
        qa_service.paper_repository.get_by_id.return_value = mock_paper
        qa_service.pdf_service.extract_text.return_value = "Test content"
        qa_service.llm_service.ask_about_paper = AsyncMock(return_value=None)
        
        with patch('pathlib.Path.exists', return_value=True):
            request = QARequest(paper_id=1, question="What is this about?")
            response = await qa_service.ask_question(request)
            
            assert response is None
    
    @pytest.mark.asyncio
    async def test_test_llm_connection(self, qa_service):
        """Test LLM connection testing"""
        from backend.app.schemas.qa import QATestResponse
        
        expected_response = QATestResponse(
            success=True,
            response_text="Test response",
            response_time=0.5
        )
        
        qa_service.llm_service.test_connection = AsyncMock(return_value=expected_response)
        
        test_request = QATestRequest(test_question="Test question")
        response = await qa_service.test_llm_connection(test_request)
        
        assert response.success is True
        assert response.response_text == "Test response"
        qa_service.llm_service.test_connection.assert_called_once_with(test_request)
    
    def test_get_history(self, qa_service, mock_qa_history):
        """Test getting Q&A history"""
        qa_service.qa_repository.get_history.return_value = ([mock_qa_history], 1)
        
        response = qa_service.get_history(paper_id=1, limit=10, offset=0)
        
        assert response.total_count == 1
        assert len(response.histories) == 1
        assert response.histories[0].id == 1
        assert response.histories[0].question == "What is this paper about?"
        assert response.paper_id == 1
    
    def test_get_history_by_id_success(self, qa_service, mock_qa_history):
        """Test getting specific Q&A history entry"""
        qa_service.qa_repository.get_by_id.return_value = mock_qa_history
        
        response = qa_service.get_history_by_id(1)
        
        assert response is not None
        assert response.id == 1
        assert response.question == "What is this paper about?"
    
    def test_get_history_by_id_not_found(self, qa_service):
        """Test getting Q&A history entry that doesn't exist"""
        qa_service.qa_repository.get_by_id.return_value = None
        
        response = qa_service.get_history_by_id(999)
        
        assert response is None
    
    def test_update_history_success(self, qa_service, mock_qa_history):
        """Test updating Q&A history entry"""
        qa_service.qa_repository.update.return_value = mock_qa_history
        
        update_data = QAHistoryUpdate(answer="Updated answer")
        response = qa_service.update_history(1, update_data)
        
        assert response is not None
        assert response.id == 1
        qa_service.qa_repository.update.assert_called_once_with(1, update_data)
    
    def test_update_history_not_found(self, qa_service):
        """Test updating Q&A history entry that doesn't exist"""
        qa_service.qa_repository.update.return_value = None
        
        update_data = QAHistoryUpdate(answer="Updated answer")
        response = qa_service.update_history(999, update_data)
        
        assert response is None
    
    def test_delete_history_success(self, qa_service):
        """Test deleting Q&A history entry"""
        qa_service.qa_repository.delete.return_value = True
        
        result = qa_service.delete_history(1)
        
        assert result is True
        qa_service.qa_repository.delete.assert_called_once_with(1)
    
    def test_delete_history_not_found(self, qa_service):
        """Test deleting Q&A history entry that doesn't exist"""
        qa_service.qa_repository.delete.return_value = False
        
        result = qa_service.delete_history(999)
        
        assert result is False
    
    def test_get_paper_history(self, qa_service, mock_qa_history):
        """Test getting all Q&A history for a paper"""
        qa_service.qa_repository.get_by_paper_id.return_value = [mock_qa_history]
        
        response = qa_service.get_paper_history(1)
        
        assert len(response) == 1
        assert response[0].id == 1
        assert response[0].paper_id == 1
    
    @pytest.mark.asyncio
    async def test_get_available_models(self, qa_service):
        """Test getting available LLM models"""
        qa_service.llm_service.get_available_models = AsyncMock(return_value=["model1", "model2"])
        
        models = await qa_service.get_available_models()
        
        assert models == ["model1", "model2"]
    
    @pytest.mark.asyncio
    async def test_get_available_models_error(self, qa_service):
        """Test getting available models with error"""
        qa_service.llm_service.get_available_models = AsyncMock(side_effect=Exception("Network error"))
        
        models = await qa_service.get_available_models()
        
        assert models == []
    
    def test_get_history_error_handling(self, qa_service):
        """Test error handling in get_history"""
        qa_service.qa_repository.get_history.side_effect = Exception("Database error")
        
        response = qa_service.get_history()
        
        assert response.total_count == 0
        assert len(response.histories) == 0
    
    def test_get_history_by_id_error_handling(self, qa_service):
        """Test error handling in get_history_by_id"""
        qa_service.qa_repository.get_by_id.side_effect = Exception("Database error")
        
        response = qa_service.get_history_by_id(1)
        
        assert response is None
    
    def test_update_history_error_handling(self, qa_service):
        """Test error handling in update_history"""
        qa_service.qa_repository.update.side_effect = Exception("Database error")
        
        update_data = QAHistoryUpdate(answer="Updated answer")
        response = qa_service.update_history(1, update_data)
        
        assert response is None
    
    def test_delete_history_error_handling(self, qa_service):
        """Test error handling in delete_history"""
        qa_service.qa_repository.delete.side_effect = Exception("Database error")
        
        result = qa_service.delete_history(1)
        
        assert result is False
    
    def test_get_paper_history_error_handling(self, qa_service):
        """Test error handling in get_paper_history"""
        qa_service.qa_repository.get_by_paper_id.side_effect = Exception("Database error")
        
        response = qa_service.get_paper_history(1)
        
        assert response == []


if __name__ == "__main__":
    pytest.main([__file__])