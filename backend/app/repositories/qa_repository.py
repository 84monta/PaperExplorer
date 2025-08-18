"""
QA History repository for database operations
"""

from typing import List, Optional, Dict, Any
from datetime import datetime, date
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import and_, or_, desc
from fastapi import HTTPException

from .base import BaseRepository
from ..models.qa_history import QAHistory
from ..models.paper import Paper


class QARepository(BaseRepository[QAHistory]):
    """Repository for QA History model operations"""
    
    def __init__(self, db: Session):
        super().__init__(QAHistory, db)
    
    def get_by_paper(self, paper_id: int, skip: int = 0, limit: int = 100) -> List[QAHistory]:
        """
        Get Q&A history for a specific paper
        
        Args:
            paper_id: Paper ID
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            List of Q&A history entries for the paper
        """
        try:
            return (
                self.db.query(QAHistory)
                .filter(QAHistory.paper_id == paper_id)
                .order_by(desc(QAHistory.created_at))
                .offset(skip)
                .limit(limit)
                .all()
            )
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    
    def get_with_paper_info(self, qa_id: int) -> Optional[QAHistory]:
        """
        Get Q&A history entry with paper information
        
        Args:
            qa_id: Q&A history ID
            
        Returns:
            Q&A history entry with paper info or None if not found
        """
        try:
            return (
                self.db.query(QAHistory)
                .options(joinedload(QAHistory.paper))
                .filter(QAHistory.id == qa_id)
                .first()
            )
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    
    def get_recent_history(
        self, 
        days: int = 30, 
        paper_id: Optional[int] = None,
        skip: int = 0, 
        limit: int = 100
    ) -> List[QAHistory]:
        """
        Get recent Q&A history entries
        
        Args:
            days: Number of days to look back
            paper_id: Optional paper ID filter
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            List of recent Q&A history entries
        """
        try:
            from datetime import timedelta
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            query = (
                self.db.query(QAHistory)
                .filter(QAHistory.created_at >= cutoff_date)
            )
            
            if paper_id:
                query = query.filter(QAHistory.paper_id == paper_id)
            
            return (
                query
                .order_by(desc(QAHistory.created_at))
                .offset(skip)
                .limit(limit)
                .all()
            )
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    
    def search_history(
        self,
        search_term: str,
        paper_id: Optional[int] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[QAHistory]:
        """
        Search Q&A history by question or answer content
        
        Args:
            search_term: Term to search for in questions and answers
            paper_id: Optional paper ID filter
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            List of matching Q&A history entries
        """
        try:
            query = self.db.query(QAHistory)
            
            # Search in question and answer fields
            search_conditions = [
                QAHistory.question.ilike(f"%{search_term}%"),
                QAHistory.answer.ilike(f"%{search_term}%")
            ]
            query = query.filter(or_(*search_conditions))
            
            if paper_id:
                query = query.filter(QAHistory.paper_id == paper_id)
            
            return (
                query
                .order_by(desc(QAHistory.created_at))
                .offset(skip)
                .limit(limit)
                .all()
            )
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    
    def count_by_paper(self, paper_id: int) -> int:
        """
        Count Q&A entries for a specific paper
        
        Args:
            paper_id: Paper ID
            
        Returns:
            Number of Q&A entries for the paper
        """
        try:
            return (
                self.db.query(QAHistory)
                .filter(QAHistory.paper_id == paper_id)
                .count()
            )
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    
    def create_qa_entry(
        self,
        paper_id: int,
        question: str,
        answer: str
    ) -> QAHistory:
        """
        Create a new Q&A history entry
        
        Args:
            paper_id: Paper ID
            question: User question
            answer: LLM answer
            
        Returns:
            Created Q&A history entry
        """
        try:
            # Verify paper exists
            paper_exists = self.db.query(Paper).filter(Paper.id == paper_id).first()
            if not paper_exists:
                raise HTTPException(status_code=404, detail="Paper not found")
            
            qa_entry = QAHistory(
                paper_id=paper_id,
                question=question,
                answer=answer
            )
            
            self.db.add(qa_entry)
            self.db.commit()
            self.db.refresh(qa_entry)
            
            return qa_entry
        except HTTPException:
            raise
        except Exception as e:
            self.db.rollback()
            raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    
    def update_answer(self, qa_id: int, new_answer: str) -> Optional[QAHistory]:
        """
        Update the answer in a Q&A history entry
        
        Args:
            qa_id: Q&A history ID
            new_answer: New answer text
            
        Returns:
            Updated Q&A history entry or None if not found
        """
        try:
            qa_entry = self.get(qa_id)
            if not qa_entry:
                return None
            
            qa_entry.answer = new_answer
            qa_entry.updated_at = datetime.utcnow()
            
            self.db.commit()
            self.db.refresh(qa_entry)
            
            return qa_entry
        except Exception as e:
            self.db.rollback()
            raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    
    def get_history_with_pagination(
        self,
        paper_id: Optional[int] = None,
        skip: int = 0,
        limit: int = 100
    ) -> tuple[List[QAHistory], int]:
        """
        Get Q&A history with pagination info
        
        Args:
            paper_id: Optional paper ID filter
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            Tuple of (history entries, total count)
        """
        try:
            query = self.db.query(QAHistory)
            
            if paper_id:
                query = query.filter(QAHistory.paper_id == paper_id)
            
            total_count = query.count()
            
            history_entries = (
                query
                .order_by(desc(QAHistory.created_at))
                .offset(skip)
                .limit(limit)
                .all()
            )
            
            return history_entries, total_count
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    
    def delete_by_paper(self, paper_id: int) -> int:
        """
        Delete all Q&A history entries for a paper
        
        Args:
            paper_id: Paper ID
            
        Returns:
            Number of deleted entries
        """
        try:
            deleted_count = (
                self.db.query(QAHistory)
                .filter(QAHistory.paper_id == paper_id)
                .delete()
            )
            
            self.db.commit()
            return deleted_count
        except Exception as e:
            self.db.rollback()
            raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    
    def get_popular_questions(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get most frequently asked questions (by similarity)
        
        Args:
            limit: Maximum number of questions to return
            
        Returns:
            List of popular questions with counts
        """
        try:
            # This is a simplified version - in production you might want
            # to implement more sophisticated similarity matching
            from sqlalchemy import func
            
            result = (
                self.db.query(
                    QAHistory.question,
                    func.count(QAHistory.id).label('count')
                )
                .group_by(QAHistory.question)
                .order_by(desc('count'))
                .limit(limit)
                .all()
            )
            
            return [
                {"question": question, "count": count}
                for question, count in result
            ]
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    
    def get_qa_statistics(self) -> Dict[str, Any]:
        """
        Get Q&A statistics
        
        Returns:
            Dictionary with various statistics
        """
        try:
            from sqlalchemy import func
            from datetime import timedelta
            
            total_qa = self.db.query(QAHistory).count()
            
            papers_with_qa = (
                self.db.query(QAHistory.paper_id)
                .distinct()
                .count()
            )
            
            avg_qa_per_paper = (
                self.db.query(func.avg(func.count(QAHistory.id)))
                .group_by(QAHistory.paper_id)
                .scalar() or 0
            )
            
            recent_qa = (
                self.db.query(QAHistory)
                .filter(QAHistory.created_at >= datetime.utcnow() - timedelta(days=7))
                .count()
            )
            
            return {
                "total_qa_entries": total_qa,
                "papers_with_qa": papers_with_qa,
                "average_qa_per_paper": float(avg_qa_per_paper),
                "recent_qa_entries": recent_qa
            }
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    
    def get_history(
        self,
        paper_id: Optional[int] = None,
        limit: int = 50,
        offset: int = 0
    ) -> tuple[List[QAHistory], int]:
        """
        Get Q&A history with pagination.
        
        Args:
            paper_id: Optional paper ID to filter by
            limit: Maximum number of records to return
            offset: Number of records to skip
            
        Returns:
            Tuple of (history entries, total count)
        """
        return self.get_history_with_pagination(paper_id, offset, limit)
    
    def get_by_paper_id(self, paper_id: int) -> List[QAHistory]:
        """
        Get all Q&A history for a specific paper.
        
        Args:
            paper_id: Paper ID
            
        Returns:
            List of Q&A history entries for the paper
        """
        return self.get_by_paper(paper_id)
    
    def create(self, qa_data) -> QAHistory:
        """
        Create a new Q&A history entry from Pydantic model.
        
        Args:
            qa_data: QAHistoryCreate Pydantic model
            
        Returns:
            Created Q&A history entry
        """
        # Convert Pydantic model to dict
        if hasattr(qa_data, 'dict'):
            data_dict = qa_data.dict()
        else:
            data_dict = qa_data
        
        return self.create_qa_entry(
            paper_id=data_dict['paper_id'],
            question=data_dict['question'],
            answer=data_dict['answer']
        )
    
    def update(self, history_id: int, update_data) -> Optional[QAHistory]:
        """
        Update Q&A history entry from Pydantic model.
        
        Args:
            history_id: ID of the history entry to update
            update_data: QAHistoryUpdate Pydantic model
            
        Returns:
            Updated Q&A history entry or None if not found
        """
        try:
            qa_entry = self.get(history_id)
            if not qa_entry:
                return None
            
            # Convert Pydantic model to dict and filter None values
            if hasattr(update_data, 'dict'):
                update_dict = {k: v for k, v in update_data.dict().items() if v is not None}
            else:
                update_dict = {k: v for k, v in update_data.items() if v is not None}
            
            for field, value in update_dict.items():
                if hasattr(qa_entry, field):
                    setattr(qa_entry, field, value)
            
            qa_entry.updated_at = datetime.utcnow()
            
            self.db.commit()
            self.db.refresh(qa_entry)
            
            return qa_entry
        except Exception as e:
            self.db.rollback()
            raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    
    def get_by_id(self, history_id: int) -> Optional[QAHistory]:
        """
        Get Q&A history entry by ID.
        
        Args:
            history_id: ID of the history entry
            
        Returns:
            Q&A history entry or None if not found
        """
        return self.get(history_id)