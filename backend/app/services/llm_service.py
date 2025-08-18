"""
LLM Service for integrating with LM Studio (OpenAI-compatible API).
Handles Q&A processing, PDF content extraction, and LLM communication.
"""
import asyncio
import time
from typing import Optional, Dict, Any, List
import httpx
from pathlib import Path
import logging

from ..config import get_settings
from ..schemas.qa import QATestRequest, QATestResponse

logger = logging.getLogger(__name__)


class LLMService:
    """Service for LLM integration with LM Studio."""
    
    def __init__(self):
        self.settings = get_settings()
        self.client = None
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize HTTP client for LM Studio API."""
        self.base_url = self.settings.llm_base_url
        self.api_key = self.settings.llm_api_key
        self.model = self.settings.llm_model
        
        # Create HTTP client with timeout
        timeout = httpx.Timeout(60.0, connect=10.0)
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=timeout,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}" if self.api_key else ""
            }
        )
    
    async def test_connection(self, test_request: QATestRequest = None) -> QATestResponse:
        """
        Test connection to LM Studio server.
        
        Args:
            test_request: Optional test request with custom question
            
        Returns:
            QATestResponse with connection test results
        """
        if test_request is None:
            test_request = QATestRequest()
        
        start_time = time.time()
        
        try:
            # First, try to get available models
            models_response = await self._get_available_models()
            if not models_response:
                return QATestResponse(
                    success=False,
                    error_message="Cannot connect to LM Studio server. Please check if LM Studio is running.",
                    response_time=time.time() - start_time
                )
            
            # Try a simple completion request
            response = await self._send_completion_request(
                messages=[
                    {"role": "user", "content": test_request.test_question}
                ],
                max_tokens=100
            )
            
            response_time = time.time() - start_time
            
            if response and "choices" in response and len(response["choices"]) > 0:
                return QATestResponse(
                    success=True,
                    response_text=response["choices"][0]["message"]["content"],
                    response_time=response_time,
                    llm_model=response.get("model", self.model)
                )
            else:
                return QATestResponse(
                    success=False,
                    error_message="Invalid response from LM Studio",
                    response_time=response_time
                )
                
        except httpx.ConnectError:
            return QATestResponse(
                success=False,
                error_message="Cannot connect to LM Studio. Please check if LM Studio is running and the URL is correct.",
                response_time=time.time() - start_time
            )
        except httpx.TimeoutException:
            return QATestResponse(
                success=False,
                error_message="Request to LM Studio timed out. The model might be loading.",
                response_time=time.time() - start_time
            )
        except Exception as e:
            logger.error(f"LLM connection test failed: {str(e)}")
            return QATestResponse(
                success=False,
                error_message=f"Unexpected error: {str(e)}",
                response_time=time.time() - start_time
            )
    
    async def _get_available_models(self) -> Optional[Dict[str, Any]]:
        """Get list of available models from LM Studio."""
        try:
            response = await self.client.get("/v1/models")
            if response.status_code == 200:
                return response.json()
            return None
        except Exception as e:
            logger.error(f"Failed to get available models: {str(e)}")
            return None
    
    async def get_available_models(self) -> List[str]:
        """
        Get list of available model names.
        
        Returns:
            List of model names
        """
        try:
            models_data = await self._get_available_models()
            if models_data and "data" in models_data:
                return [model["id"] for model in models_data["data"]]
            return []
        except Exception as e:
            logger.error(f"Failed to get model list: {str(e)}")
            return []
    
    async def _send_completion_request(
        self, 
        messages: List[Dict[str, str]], 
        max_tokens: int = 2000,
        temperature: float = 0.7
    ) -> Optional[Dict[str, Any]]:
        """
        Send completion request to LM Studio.
        
        Args:
            messages: List of messages in OpenAI format
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            
        Returns:
            Response from LM Studio API
        """
        try:
            payload = {
                "model": self.model,
                "messages": messages,
                "max_tokens": max_tokens,
                "temperature": temperature,
                "stream": False
            }
            
            response = await self.client.post("/v1/chat/completions", json=payload)
            
            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"LLM API error: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Failed to send completion request: {str(e)}")
            return None
    
    async def ask_about_paper(
        self, 
        paper_content: str, 
        question: str, 
        paper_title: str = ""
    ) -> Optional[str]:
        """
        Ask a question about a paper using LLM.
        
        Args:
            paper_content: Extracted text content from the paper
            question: User's question about the paper
            paper_title: Title of the paper for context
            
        Returns:
            LLM's answer or None if failed
        """
        try:
            # Create prompt combining paper content and question
            system_prompt = self._create_system_prompt()
            user_prompt = self._create_user_prompt(paper_content, question, paper_title)
            
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
            
            response = await self._send_completion_request(messages, max_tokens=2000)
            
            if response and "choices" in response and len(response["choices"]) > 0:
                return response["choices"][0]["message"]["content"].strip()
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to ask about paper: {str(e)}")
            return None
    
    def _create_system_prompt(self) -> str:
        """Create system prompt for paper Q&A."""
        return """You are an AI assistant specialized in analyzing academic papers. 
Your task is to answer questions about the content of research papers based on the provided text.

Guidelines:
- Provide accurate, detailed answers based only on the information in the paper
- If the paper doesn't contain enough information to answer the question, say so clearly
- Use clear, academic language appropriate for researchers
- Structure your answers logically with key points
- When relevant, quote specific sections or findings from the paper
- If asked about methodology, explain it clearly
- If asked about results, summarize the key findings
- Be objective and avoid speculation beyond what's stated in the paper

Always base your answers on the paper content provided and indicate if information is not available in the text."""
    
    def _create_user_prompt(self, paper_content: str, question: str, paper_title: str = "") -> str:
        """
        Create user prompt combining paper content and question.
        
        Args:
            paper_content: Extracted text from the paper
            question: User's question
            paper_title: Title of the paper
            
        Returns:
            Formatted prompt for LLM
        """
        title_section = f"Paper Title: {paper_title}\n\n" if paper_title else ""
        
        # Truncate content if too long (keep within token limits)
        max_content_length = 8000  # Approximate token limit consideration
        if len(paper_content) > max_content_length:
            paper_content = paper_content[:max_content_length] + "\n\n[Content truncated due to length...]"
        
        prompt = f"""{title_section}Paper Content:
{paper_content}

Question: {question}

Please answer the question based on the paper content above."""
        
        return prompt
    
    async def close(self):
        """Close the HTTP client."""
        if self.client:
            await self.client.aclose()


# Global LLM service instance
_llm_service: Optional[LLMService] = None


def get_llm_service() -> LLMService:
    """Get or create LLM service instance."""
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service


async def cleanup_llm_service():
    """Cleanup LLM service on shutdown."""
    global _llm_service
    if _llm_service:
        await _llm_service.close()
        _llm_service = None