"""
QA History model for storing question and answer pairs related to papers.
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from ..database import Base


class QAHistory(Base):
    """
    Model for storing Q&A history between users and LLM about papers.
    """
    __tablename__ = "qa_histories"

    id = Column(Integer, primary_key=True, index=True)
    
    # Foreign key to paper
    paper_id = Column(Integer, ForeignKey("papers.id"), nullable=False, index=True)
    
    # Q&A content
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    paper = relationship("Paper", back_populates="qa_histories")
    
    def __repr__(self):
        return f"<QAHistory(id={self.id}, paper_id={self.paper_id}, question='{self.question[:50]}...')>"
    
    @property
    def question_preview(self) -> str:
        """Get a preview of the question for display in history list."""
        if len(self.question) <= 100:
            return self.question
        return self.question[:97] + "..."
    
    @property
    def answer_preview(self) -> str:
        """Get a preview of the answer for display in tooltips."""
        if len(self.answer) <= 200:
            return self.answer
        return self.answer[:197] + "..."