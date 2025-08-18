"""
Tests for LLM Service
"""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
import httpx

from backend.app.services.llm_service import LLMService, get_llm_service
from backend.app.schemas.qa import QATestRequest, QATestResponse


class TestLLMService:
    """Test cases for LLM Service"""
    
    @pytest.fixture
    def llm_service(self):
        """Create LLM service instance for testing"""
        with patch('backend.app.services.llm_service.get_settings') as mock_settings:
            mock_settings.return_value.llm_base_url = "http://localhost:1234"
            mock_settings.return_value.llm_api_key = "test-key"
            mock_settings.return_value.llm_model = "test-model"
            
            service = LLMService()
            return service
    
    @pytest.mark.asyncio
    async def test_test_connection_success(self, llm_service):
        """Test successful LLM connection test"""
        # Mock successful responses
        mock_models_response = {
            "data": [{"id": "test-model"}]
        }
        
        mock_completion_response = {
            "choices": [
                {
                    "message": {
                        "content": "Hello! I'm working correctly."
                    }
                }
            ],
            "model": "test-model"
        }
        
        with patch.object(llm_service.client, 'get') as mock_get, \
             patch.object(llm_service.client, 'post') as mock_post:
            
            # Mock models endpoint
            mock_get.return_value.status_code = 200
            mock_get.return_value.json.return_value = mock_models_response
            
            # Mock completion endpoint
            mock_post.return_value.status_code = 200
            mock_post.return_value.json.return_value = mock_completion_response
            
            # Test connection
            result = await llm_service.test_connection()
            
            assert result.success is True
            assert result.response_text == "Hello! I'm working correctly."
            assert result.llm_model == "test-model"
            assert result.error_message is None
    
    @pytest.mark.asyncio
    async def test_test_connection_no_models(self, llm_service):
        """Test connection test when no models available"""
        with patch.object(llm_service.client, 'get') as mock_get:
            mock_get.return_value.status_code = 404
            
            result = await llm_service.test_connection()
            
            assert result.success is False
            assert "Cannot connect to LM Studio server" in result.error_message
    
    @pytest.mark.asyncio
    async def test_test_connection_network_error(self, llm_service):
        """Test connection test with network error"""
        with patch.object(llm_service.client, 'get') as mock_get:
            mock_get.side_effect = httpx.ConnectError("Connection failed")
            
            result = await llm_service.test_connection()
            
            assert result.success is False
            assert "Cannot connect to LM Studio" in result.error_message
    
    @pytest.mark.asyncio
    async def test_test_connection_timeout(self, llm_service):
        """Test connection test with timeout"""
        with patch.object(llm_service.client, 'get') as mock_get:
            mock_get.side_effect = httpx.TimeoutException("Request timed out")
            
            result = await llm_service.test_connection()
            
            assert result.success is False
            assert "timed out" in result.error_message
    
    @pytest.mark.asyncio
    async def test_get_available_models_success(self, llm_service):
        """Test getting available models successfully"""
        mock_response = {
            "data": [
                {"id": "model-1"},
                {"id": "model-2"}
            ]
        }
        
        with patch.object(llm_service.client, 'get') as mock_get:
            mock_get.return_value.status_code = 200
            mock_get.return_value.json.return_value = mock_response
            
            models = await llm_service.get_available_models()
            
            assert models == ["model-1", "model-2"]
    
    @pytest.mark.asyncio
    async def test_get_available_models_error(self, llm_service):
        """Test getting available models with error"""
        with patch.object(llm_service.client, 'get') as mock_get:
            mock_get.side_effect = Exception("Network error")
            
            models = await llm_service.get_available_models()
            
            assert models == []
    
    @pytest.mark.asyncio
    async def test_ask_about_paper_success(self, llm_service):
        """Test asking about paper successfully"""
        paper_content = "This is a test paper about machine learning."
        question = "What is this paper about?"
        paper_title = "Test Paper"
        
        mock_response = {
            "choices": [
                {
                    "message": {
                        "content": "This paper is about machine learning techniques."
                    }
                }
            ]
        }
        
        with patch.object(llm_service.client, 'post') as mock_post:
            mock_post.return_value.status_code = 200
            mock_post.return_value.json.return_value = mock_response
            
            answer = await llm_service.ask_about_paper(paper_content, question, paper_title)
            
            assert answer == "This paper is about machine learning techniques."
            
            # Verify the request was made with correct parameters
            mock_post.assert_called_once()
            call_args = mock_post.call_args
            assert call_args[1]['json']['messages'][0]['role'] == 'system'
            assert call_args[1]['json']['messages'][1]['role'] == 'user'
            assert question in call_args[1]['json']['messages'][1]['content']
            assert paper_content in call_args[1]['json']['messages'][1]['content']
    
    @pytest.mark.asyncio
    async def test_ask_about_paper_api_error(self, llm_service):
        """Test asking about paper with API error"""
        with patch.object(llm_service.client, 'post') as mock_post:
            mock_post.return_value.status_code = 500
            mock_post.return_value.text = "Internal server error"
            
            answer = await llm_service.ask_about_paper("content", "question")
            
            assert answer is None
    
    @pytest.mark.asyncio
    async def test_ask_about_paper_network_error(self, llm_service):
        """Test asking about paper with network error"""
        with patch.object(llm_service.client, 'post') as mock_post:
            mock_post.side_effect = Exception("Network error")
            
            answer = await llm_service.ask_about_paper("content", "question")
            
            assert answer is None
    
    def test_create_system_prompt(self, llm_service):
        """Test system prompt creation"""
        prompt = llm_service._create_system_prompt()
        
        assert "academic papers" in prompt.lower()
        assert "research" in prompt.lower()
        assert "answer questions" in prompt.lower()
    
    def test_create_user_prompt(self, llm_service):
        """Test user prompt creation"""
        paper_content = "This is test content."
        question = "What is this about?"
        paper_title = "Test Paper"
        
        prompt = llm_service._create_user_prompt(paper_content, question, paper_title)
        
        assert paper_title in prompt
        assert paper_content in prompt
        assert question in prompt
        assert "Paper Title:" in prompt
        assert "Paper Content:" in prompt
        assert "Question:" in prompt
    
    def test_create_user_prompt_long_content(self, llm_service):
        """Test user prompt creation with long content"""
        # Create content longer than max length
        paper_content = "A" * 10000
        question = "What is this about?"
        
        prompt = llm_service._create_user_prompt(paper_content, question)
        
        assert "[Content truncated due to length...]" in prompt
        assert len(prompt) < len(paper_content) + 1000  # Should be truncated
    
    @pytest.mark.asyncio
    async def test_close(self, llm_service):
        """Test closing the service"""
        llm_service.client = AsyncMock()
        
        await llm_service.close()
        
        llm_service.client.aclose.assert_called_once()
    
    def test_get_llm_service_singleton(self):
        """Test that get_llm_service returns singleton"""
        with patch('backend.app.services.llm_service.get_settings') as mock_settings:
            mock_settings.return_value.llm_base_url = "http://localhost:1234"
            mock_settings.return_value.llm_api_key = "test-key"
            mock_settings.return_value.llm_model = "test-model"
            
            service1 = get_llm_service()
            service2 = get_llm_service()
            
            assert service1 is service2


if __name__ == "__main__":
    pytest.main([__file__])