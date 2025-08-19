"""
Q&A Service for managing question-answer interactions with papers using LLM.
Integrates PDF extraction, LLM communication, and history management.
"""
import time
import logging
from typing import Optional, List
from pathlib import Path

from sqlalchemy.orm import Session
from ..database import get_db
from ..models.paper import Paper
from ..models.qa_history import QAHistory
from ..repositories.qa_repository import QARepository
from ..repositories.paper_repository import PaperRepository
from ..schemas.qa import (
    QARequest, QAResponse, QAHistoryCreate, QAHistoryUpdate, 
    QAHistoryResponse, QAHistoryListResponse, QATestRequest, QATestResponse
)
from .llm_service import get_llm_service
from .pdf_service import get_pdf_service

logger = logging.getLogger(__name__)


class QAServiceError(Exception):
    """Custom exception for Q&A service errors."""
    pass


class QAService:
    """Service for managing Q&A interactions with papers."""
    
    def __init__(self, db: Session):
        self.db = db
        self.qa_repository = QARepository(db)
        self.paper_repository = PaperRepository(db)
        self.llm_service = get_llm_service()
        self.pdf_service = get_pdf_service()
    
    async def ask_question(self, qa_request: QARequest) -> QAResponse:
        """
        Process a Q&A request about a paper.
        
        Args:
            qa_request: Q&A request with paper ID and question
            
        Returns:
            QAResponse with answer and metadata
            
        Raises:
            QAServiceError: If processing fails for any reason
        """
        start_time = time.time()
        
        # Get paper from database
        paper = self.paper_repository.get_by_id(qa_request.paper_id)
        if not paper:
            raise QAServiceError(f"Paper with ID {qa_request.paper_id} not found.")
        
        # Check if paper has PDF
        if not paper.pdf_path or not Path(paper.pdf_path).exists():
            raise QAServiceError(f"PDF not found for paper '{paper.title}'.")
        
        # Extract text from PDF
        try:
            pdf_content = self.pdf_service.extract_text(Path(paper.pdf_path))
            if not pdf_content:
                raise QAServiceError(f"Failed to extract text from PDF for paper '{paper.title}'. The PDF might be empty or corrupted.")
        except Exception as e:
            logger.error(f"PDF text extraction failed for {paper.pdf_path}: {e}", exc_info=True)
            raise QAServiceError(f"Failed to process PDF for paper '{paper.title}'.")
        
        # Ask LLM
        try:
            answer = await self.llm_service.ask_about_paper(
                paper_content=pdf_content,
                question=qa_request.question,
                paper_title=paper.title
            )
            if not answer:
                raise QAServiceError("LLM failed to generate an answer. It might be unavailable or timed out.")
        except Exception as e:
            logger.error(f"LLM service failed during Q&A: {e}", exc_info=True)
            raise QAServiceError("An error occurred while communicating with the LLM.")
        
        # Save to history
        qa_history_data = QAHistoryCreate(
            paper_id=qa_request.paper_id,
            question=qa_request.question,
            answer=answer
        )
        qa_history = self.qa_repository.create(qa_history_data)
        
        processing_time = time.time() - start_time
        
        return QAResponse(
            question=qa_request.question,
            answer=answer,
            paper_id=qa_request.paper_id,
            paper_title=paper.title,
            processing_time=processing_time,
            qa_history_id=qa_history.id
        )
    
    async def test_llm_connection(self, test_request: QATestRequest = None) -> QATestResponse:
        """
        Test LLM connection.
        
        Args:
            test_request: Optional test request
            
        Returns:
            Test response with connection status
        """
        return await self.llm_service.test_connection(test_request)
    
    def get_history(
        self, 
        paper_id: Optional[int] = None, 
        limit: int = 50, 
        offset: int = 0
    ) -> QAHistoryListResponse:
        """
        Get Q&A history.
        
        Args:
            paper_id: Optional paper ID to filter by
            limit: Maximum number of records to return
            offset: Number of records to skip
            
        Returns:
            List of Q&A history entries
        """
        try:
            histories, total_count = self.qa_repository.get_history(
                paper_id=paper_id,
                limit=limit,
                offset=offset
            )
            
            history_responses = []
            for history in histories:
                history_response = QAHistoryResponse(
                    id=history.id,
                    paper_id=history.paper_id,
                    question=history.question,
                    answer=history.answer,
                    created_at=history.created_at,
                    updated_at=history.updated_at,
                    question_preview=history.question_preview,
                    answer_preview=history.answer_preview
                )
                history_responses.append(history_response)
            
            return QAHistoryListResponse(
                histories=history_responses,
                total_count=total_count,
                paper_id=paper_id
            )
            
        except Exception as e:
            logger.error(f"Failed to get Q&A history: {str(e)}")
            return QAHistoryListResponse(histories=[], total_count=0, paper_id=paper_id)
    
    def get_history_by_id(self, history_id: int) -> Optional[QAHistoryResponse]:
        """
        Get specific Q&A history entry by ID.
        
        Args:
            history_id: ID of the history entry
            
        Returns:
            Q&A history entry or None if not found
        """
        try:
            history = self.qa_repository.get_by_id(history_id)
            if not history:
                return None
            
            return QAHistoryResponse(
                id=history.id,
                paper_id=history.paper_id,
                question=history.question,
                answer=history.answer,
                created_at=history.created_at,
                updated_at=history.updated_at,
                question_preview=history.question_preview,
                answer_preview=history.answer_preview
            )
            
        except Exception as e:
            logger.error(f"Failed to get Q&A history by ID {history_id}: {str(e)}")
            return None
    
    def update_history(self, history_id: int, update_data: QAHistoryUpdate) -> Optional[QAHistoryResponse]:
        """
        Update Q&A history entry.
        
        Args:
            history_id: ID of the history entry to update
            update_data: Update data
            
        Returns:
            Updated Q&A history entry or None if failed
        """
        try:
            history = self.qa_repository.update(history_id, update_data)
            if not history:
                return None
            
            return QAHistoryResponse(
                id=history.id,
                paper_id=history.paper_id,
                question=history.question,
                answer=history.answer,
                created_at=history.created_at,
                updated_at=history.updated_at,
                question_preview=history.question_preview,
                answer_preview=history.answer_preview
            )
            
        except Exception as e:
            logger.error(f"Failed to update Q&A history {history_id}: {str(e)}")
            return None
    
    def delete_history(self, history_id: int) -> bool:
        """
        Delete Q&A history entry.
        
        Args:
            history_id: ID of the history entry to delete
            
        Returns:
            True if deleted successfully, False otherwise
        """
        try:
            return self.qa_repository.delete(history_id)
        except Exception as e:
            logger.error(f"Failed to delete Q&A history {history_id}: {str(e)}")
            return False
    
    def get_paper_history(self, paper_id: int) -> List[QAHistoryResponse]:
        """
        Get all Q&A history for a specific paper.
        
        Args:
            paper_id: ID of the paper
            
        Returns:
            List of Q&A history entries for the paper
        """
        try:
            histories = self.qa_repository.get_by_paper_id(paper_id)
            
            history_responses = []
            for history in histories:
                history_response = QAHistoryResponse(
                    id=history.id,
                    paper_id=history.paper_id,
                    question=history.question,
                    answer=history.answer,
                    created_at=history.created_at,
                    updated_at=history.updated_at,
                    question_preview=history.question_preview,
                    answer_preview=history.answer_preview
                )
                history_responses.append(history_response)
            
            return history_responses
            
        except Exception as e:
            logger.error(f"Failed to get paper history for paper {paper_id}: {str(e)}")
            return []
    
    async def get_available_models(self) -> List[str]:
        """
        Get list of available LLM models.
        
        Returns:
            List of model names
        """
        try:
            return await self.llm_service.get_available_models()
        except Exception as e:
            logger.error(f"Failed to get available models: {str(e)}")
            return []


def get_qa_service(db: Session = None) -> QAService:
    """
    Get QA service instance.
    
    Args:
        db: Database session
        
    Returns:
        QAService instance
    """
    if db is None:
        db = next(get_db())
    return QAService(db)