"""
Paper model for storing academic paper information.
"""
from sqlalchemy import Column, Integer, String, Text, Date, DateTime, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime, date
from ..database import Base


class Paper(Base):
    """
    Model for storing academic paper information from Arxiv and PubMed.
    """
    __tablename__ = "papers"

    id = Column(Integer, primary_key=True, index=True)
    
    # External IDs
    arxiv_id = Column(String(50), nullable=True, index=True)
    pubmed_id = Column(String(50), nullable=True, index=True)
    
    # Paper metadata
    title = Column(Text, nullable=False)
    authors = Column(Text, nullable=False)
    journal = Column(String(255), nullable=True)
    published_date = Column(Date, nullable=False)
    
    # Abstract information
    abstract = Column(Text, nullable=False)
    abstract_ja = Column(Text, nullable=True)  # Japanese translation
    
    # File information
    pdf_path = Column(String(500), nullable=True)
    downloaded_at = Column(DateTime, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    qa_histories = relationship("QAHistory", back_populates="paper", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Paper(id={self.id}, title='{self.title[:50]}...', authors='{self.authors[:30]}...')>"
    
    @property
    def is_downloaded(self) -> bool:
        """Check if the paper PDF has been downloaded."""
        return self.pdf_path is not None and self.downloaded_at is not None
    
    @property
    def source(self) -> str:
        """Get the source of the paper (arxiv or pubmed)."""
        if self.arxiv_id:
            return "arxiv"
        elif self.pubmed_id:
            return "pubmed"
        return "unknown"