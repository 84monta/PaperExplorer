"""
Pydantic schemas for QA History model and related API operations.
"""
from pydantic import BaseModel, Field, validator
from typing import Optional, List
from datetime import datetime


class QAHistoryBase(BaseModel):
    """Base schema for QA History with common fields."""
    question: str = Field(..., min_length=1, max_length=5000, description="User question")
    answer: str = Field(..., min_length=1, description="LLM answer")


class QAHistoryCreate(QAHistoryBase):
    """Schema for creating a new QA history entry."""
    paper_id: int = Field(..., gt=0, description="ID of the paper this Q&A relates to")


class QAHistoryUpdate(BaseModel):
    """Schema for updating an existing QA history entry."""
    question: Optional[str] = Field(None, min_length=1, max_length=5000)
    answer: Optional[str] = Field(None, min_length=1)


class QAHistoryResponse(QAHistoryBase):
    """Schema for QA history API responses."""
    id: int
    paper_id: int
    created_at: datetime
    updated_at: datetime
    question_preview: str
    answer_preview: str
    
    class Config:
        from_attributes = True


class QARequest(BaseModel):
    """Schema for Q&A requests to LLM."""
    paper_id: int = Field(..., gt=0, description="ID of the paper to ask about")
    question: str = Field(..., min_length=1, max_length=5000, description="Question to ask about the paper")
    
    @validator('question')
    def validate_question(cls, v):
        """Validate question content."""
        # Remove excessive whitespace
        v = ' '.join(v.split())
        if len(v.strip()) == 0:
            raise ValueError('Question cannot be empty or only whitespace')
        return v


class QAResponse(BaseModel):
    """Schema for Q&A responses from LLM."""
    question: str
    answer: str
    paper_id: int
    paper_title: str
    processing_time: float
    qa_history_id: int
    
    class Config:
        from_attributes = True


class QAHistoryListResponse(BaseModel):
    """Schema for QA history list responses."""
    histories: List[QAHistoryResponse]
    total_count: int
    paper_id: Optional[int] = None


class QATestRequest(BaseModel):
    """Schema for testing LLM connection."""
    test_question: str = Field(
        default="Hello, are you working correctly?",
        description="Test question to verify LLM connection"
    )


class QATestResponse(BaseModel):
    """Schema for LLM connection test responses."""
    success: bool
    response_text: Optional[str] = None
    error_message: Optional[str] = None
    response_time: float
    llm_model: Optional[str] = None