"""
Q&A API endpoints for paper question-answering functionality.
"""
import logging
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..schemas.qa import (
    QARequest, QAResponse, QAHistoryUpdate, QAHistoryResponse, 
    QAHistoryListResponse, QATestRequest, QATestResponse
)
from ..services.qa_service import get_qa_service, QAServiceError

router = APIRouter(tags=["Q&A"])
logger = logging.getLogger(__name__)


@router.post("/ask", response_model=QAResponse)
async def ask_question(
    qa_request: QARequest,
    db: Session = Depends(get_db)
):
    """
    Ask a question about a paper using LLM.
    
    Args:
        qa_request: Q&A request with paper ID and question
        db: Database session
        
    Returns:
        Q&A response with answer and metadata
        
    Raises:
        HTTPException: If paper not found, PDF not available, or LLM fails
    """
    qa_service = get_qa_service(db)
    
    try:
        response = await qa_service.ask_question(qa_request)
        return response
        
    except QAServiceError as e:
        logger.warning(f"Q&A service error: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"An unexpected error occurred during Q&A: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected internal server error occurred."
        )


@router.post("/test", response_model=QATestResponse)
async def test_llm_connection(
    test_request: QATestRequest = QATestRequest(),
    db: Session = Depends(get_db)
):
    """
    Test LLM connection.
    
    Args:
        test_request: Optional test request with custom question
        db: Database session
        
    Returns:
        Test response with connection status
    """
    qa_service = get_qa_service(db)
    
    try:
        return await qa_service.test_llm_connection(test_request)
    except Exception as e:
        return QATestResponse(
            success=False,
            error_message=f"Test failed: {str(e)}",
            response_time=0.0
        )


@router.get("/history", response_model=QAHistoryListResponse)
async def get_qa_history(
    paper_id: Optional[int] = None,
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    """
    Get Q&A history.
    
    Args:
        paper_id: Optional paper ID to filter by
        limit: Maximum number of records to return (default: 50)
        offset: Number of records to skip (default: 0)
        db: Database session
        
    Returns:
        List of Q&A history entries with pagination info
    """
    if limit > 100:
        limit = 100  # Prevent excessive data retrieval
    
    qa_service = get_qa_service(db)
    return qa_service.get_history(paper_id=paper_id, limit=limit, offset=offset)


@router.get("/history/{history_id}", response_model=QAHistoryResponse)
async def get_qa_history_by_id(
    history_id: int,
    db: Session = Depends(get_db)
):
    """
    Get specific Q&A history entry by ID.
    
    Args:
        history_id: ID of the history entry
        db: Database session
        
    Returns:
        Q&A history entry
        
    Raises:
        HTTPException: If history entry not found
    """
    qa_service = get_qa_service(db)
    history = qa_service.get_history_by_id(history_id)
    
    if not history:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Q&A history entry with ID {history_id} not found"
        )
    
    return history


@router.put("/history/{history_id}", response_model=QAHistoryResponse)
async def update_qa_history(
    history_id: int,
    update_data: QAHistoryUpdate,
    db: Session = Depends(get_db)
):
    """
    Update Q&A history entry.
    
    Args:
        history_id: ID of the history entry to update
        update_data: Update data (question and/or answer)
        db: Database session
        
    Returns:
        Updated Q&A history entry
        
    Raises:
        HTTPException: If history entry not found or update fails
    """
    qa_service = get_qa_service(db)
    updated_history = qa_service.update_history(history_id, update_data)
    
    if not updated_history:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Q&A history entry with ID {history_id} not found or update failed"
        )
    
    return updated_history


@router.delete("/history/{history_id}")
async def delete_qa_history(
    history_id: int,
    db: Session = Depends(get_db)
):
    """
    Delete Q&A history entry.
    
    Args:
        history_id: ID of the history entry to delete
        db: Database session
        
    Returns:
        Success message
        
    Raises:
        HTTPException: If history entry not found or deletion fails
    """
    qa_service = get_qa_service(db)
    success = qa_service.delete_history(history_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Q&A history entry with ID {history_id} not found or deletion failed"
        )
    
    return {"message": f"Q&A history entry {history_id} deleted successfully"}


@router.get("/papers/{paper_id}/history", response_model=List[QAHistoryResponse])
async def get_paper_qa_history(
    paper_id: int,
    db: Session = Depends(get_db)
):
    """
    Get all Q&A history for a specific paper.
    
    Args:
        paper_id: ID of the paper
        db: Database session
        
    Returns:
        List of Q&A history entries for the paper
    """
    qa_service = get_qa_service(db)
    return qa_service.get_paper_history(paper_id)


@router.get("/models", response_model=List[str])
async def get_available_models(db: Session = Depends(get_db)):
    """
    Get list of available LLM models.
    
    Args:
        db: Database session
        
    Returns:
        List of model names
    """
    qa_service = get_qa_service(db)
    return await qa_service.get_available_models()