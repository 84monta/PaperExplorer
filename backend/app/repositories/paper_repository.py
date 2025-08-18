"""
Paper repository for database operations
"""

from typing import List, Optional, Dict, Any
from datetime import date, datetime
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, func
from fastapi import HTTPException

from .base import BaseRepository
from ..models.paper import Paper


class PaperRepository(BaseRepository[Paper]):
    """Repository for Paper model operations"""
    
    def __init__(self, db: Session):
        super().__init__(Paper, db)
    
    def get_by_external_id(self, arxiv_id: Optional[str] = None, pubmed_id: Optional[str] = None) -> Optional[Paper]:
        """
        Get paper by external ID (ArXiv or PubMed)
        
        Args:
            arxiv_id: ArXiv ID
            pubmed_id: PubMed ID
            
        Returns:
            Paper instance or None if not found
        """
        try:
            query = self.db.query(Paper)
            conditions = []
            
            if arxiv_id:
                conditions.append(Paper.arxiv_id == arxiv_id)
            if pubmed_id:
                conditions.append(Paper.pubmed_id == pubmed_id)
            
            if not conditions:
                return None
            
            return query.filter(or_(*conditions)).first()
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    
    def search_papers(
        self,
        search_term: Optional[str] = None,
        journal: Optional[str] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        downloaded_only: Optional[bool] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[Paper]:
        """
        Search papers with multiple criteria
        
        Args:
            search_term: Search in title, authors, abstract
            journal: Filter by journal name
            start_date: Filter by publication date (from)
            end_date: Filter by publication date (to)
            downloaded_only: Filter by download status
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            List of matching papers
        """
        try:
            query = self.db.query(Paper)
            
            # Text search in title, authors, abstract
            if search_term:
                search_conditions = [
                    Paper.title.ilike(f"%{search_term}%"),
                    Paper.authors.ilike(f"%{search_term}%"),
                    Paper.abstract.ilike(f"%{search_term}%")
                ]
                query = query.filter(or_(*search_conditions))
            
            # Journal filter
            if journal:
                query = query.filter(Paper.journal.ilike(f"%{journal}%"))
            
            # Date range filter
            if start_date:
                query = query.filter(Paper.published_date >= start_date)
            if end_date:
                query = query.filter(Paper.published_date <= end_date)
            
            # Download status filter
            if downloaded_only is not None:
                if downloaded_only:
                    query = query.filter(Paper.pdf_path.isnot(None))
                else:
                    query = query.filter(Paper.pdf_path.is_(None))
            
            # Order by publication date (newest first)
            query = query.order_by(desc(Paper.published_date))
            
            return query.offset(skip).limit(limit).all()
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    
    def count_papers(
        self,
        search_term: Optional[str] = None,
        journal: Optional[str] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        downloaded_only: Optional[bool] = None
    ) -> int:
        """
        Count papers matching search criteria
        
        Args:
            search_term: Search in title, authors, abstract
            journal: Filter by journal name
            start_date: Filter by publication date (from)
            end_date: Filter by publication date (to)
            downloaded_only: Filter by download status
            
        Returns:
            Number of matching papers
        """
        try:
            query = self.db.query(Paper)
            
            # Apply same filters as search_papers
            if search_term:
                search_conditions = [
                    Paper.title.ilike(f"%{search_term}%"),
                    Paper.authors.ilike(f"%{search_term}%"),
                    Paper.abstract.ilike(f"%{search_term}%")
                ]
                query = query.filter(or_(*search_conditions))
            
            if journal:
                query = query.filter(Paper.journal.ilike(f"%{journal}%"))
            
            if start_date:
                query = query.filter(Paper.published_date >= start_date)
            if end_date:
                query = query.filter(Paper.published_date <= end_date)
            
            if downloaded_only is not None:
                if downloaded_only:
                    query = query.filter(Paper.pdf_path.isnot(None))
                else:
                    query = query.filter(Paper.pdf_path.is_(None))
            
            return query.count()
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    
    def get_downloaded_papers(self, skip: int = 0, limit: int = 100) -> List[Paper]:
        """
        Get papers that have been downloaded
        
        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            List of downloaded papers
        """
        try:
            return (
                self.db.query(Paper)
                .filter(Paper.pdf_path.isnot(None))
                .order_by(desc(Paper.downloaded_at))
                .offset(skip)
                .limit(limit)
                .all()
            )
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    
    def get_recent_papers(self, days: int = 7, skip: int = 0, limit: int = 100) -> List[Paper]:
        """
        Get papers published in the last N days
        
        Args:
            days: Number of days to look back
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            List of recent papers
        """
        try:
            from datetime import timedelta
            cutoff_date = date.today() - timedelta(days=days)
            
            return (
                self.db.query(Paper)
                .filter(Paper.published_date >= cutoff_date)
                .order_by(desc(Paper.published_date))
                .offset(skip)
                .limit(limit)
                .all()
            )
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    
    def update_download_status(self, paper_id: int, pdf_path: str) -> Optional[Paper]:
        """
        Update paper download status and path
        
        Args:
            paper_id: Paper ID
            pdf_path: Path to downloaded PDF file
            
        Returns:
            Updated paper instance or None if not found
        """
        try:
            paper = self.get(paper_id)
            if not paper:
                return None
            
            paper.pdf_path = pdf_path
            paper.downloaded_at = datetime.utcnow()
            
            self.db.commit()
            self.db.refresh(paper)
            return paper
        except Exception as e:
            self.db.rollback()
            raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    
    def get_by_journal(self, journal: str, skip: int = 0, limit: int = 100) -> List[Paper]:
        """
        Get papers by journal name
        
        Args:
            journal: Journal name
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            List of papers from the journal
        """
        try:
            return (
                self.db.query(Paper)
                .filter(Paper.journal.ilike(f"%{journal}%"))
                .order_by(desc(Paper.published_date))
                .offset(skip)
                .limit(limit)
                .all()
            )
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    
    def delete_with_file_cleanup(self, paper_id: int) -> bool:
        """
        Delete paper and clean up associated PDF file
        
        Args:
            paper_id: Paper ID
            
        Returns:
            True if deleted successfully, False if not found
        """
        try:
            paper = self.get(paper_id)
            if not paper:
                return False
            
            # Store PDF path for cleanup
            pdf_path = paper.pdf_path
            
            # Delete from database
            self.db.delete(paper)
            self.db.commit()
            
            # Clean up PDF file if it exists
            if pdf_path:
                import os
                try:
                    if os.path.exists(pdf_path):
                        os.remove(pdf_path)
                except OSError:
                    # Log error but don't fail the operation
                    pass
            
            return True
        except Exception as e:
            self.db.rollback()
            raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    
    def bulk_create(self, papers_data: List[Dict[str, Any]]) -> List[Paper]:
        """
        Create multiple papers in a single transaction
        
        Args:
            papers_data: List of paper data dictionaries
            
        Returns:
            List of created paper instances
        """
        try:
            papers = []
            for paper_data in papers_data:
                paper = Paper(**paper_data)
                papers.append(paper)
                self.db.add(paper)
            
            self.db.commit()
            
            # Refresh all papers to get IDs
            for paper in papers:
                self.db.refresh(paper)
            
            return papers
        except Exception as e:
            self.db.rollback()
            raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    
    def update_abstract_translation(self, paper_id: int, translation: str) -> Optional[Paper]:
        """
        Update paper abstract translation
        
        Args:
            paper_id: Paper ID
            translation: Japanese translation of the abstract
            
        Returns:
            Updated paper instance or None if not found
        """
        try:
            paper = self.get(paper_id)
            if not paper:
                return None
            
            paper.abstract_ja = translation
            
            self.db.commit()
            self.db.refresh(paper)
            return paper
        except Exception as e:
            self.db.rollback()
            raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    
    def get_untranslated_papers(self, skip: int = 0, limit: int = 100) -> List[Paper]:
        """
        Get papers that have abstracts but no Japanese translation
        
        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            List of papers needing translation
        """
        try:
            return (
                self.db.query(Paper)
                .filter(
                    and_(
                        Paper.abstract.isnot(None),
                        Paper.abstract != "",
                        Paper.abstract_ja.is_(None)
                    )
                )
                .order_by(desc(Paper.published_date))
                .offset(skip)
                .limit(limit)
                .all()
            )
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    
    def count_untranslated_papers(self) -> int:
        """
        Count papers that need translation
        
        Returns:
            Number of papers needing translation
        """
        try:
            return (
                self.db.query(Paper)
                .filter(
                    and_(
                        Paper.abstract.isnot(None),
                        Paper.abstract != "",
                        Paper.abstract_ja.is_(None)
                    )
                )
                .count()
            )
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    
    def get_by_arxiv_id(self, arxiv_id: str) -> Optional[Paper]:
        """
        Get paper by ArXiv ID
        
        Args:
            arxiv_id: ArXiv ID
            
        Returns:
            Paper instance or None if not found
        """
        try:
            return self.db.query(Paper).filter(Paper.arxiv_id == arxiv_id).first()
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    
    def get_by_pubmed_id(self, pubmed_id: str) -> Optional[Paper]:
        """
        Get paper by PubMed ID
        
        Args:
            pubmed_id: PubMed ID
            
        Returns:
            Paper instance or None if not found
        """
        try:
            return self.db.query(Paper).filter(Paper.pubmed_id == pubmed_id).first()
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    
    def search_by_title(self, title: str, similarity_threshold: float = 0.8) -> List[Paper]:
        """
        Search papers by title similarity
        
        Args:
            title: Title to search for
            similarity_threshold: Similarity threshold (not used in simple implementation)
            
        Returns:
            List of papers with similar titles
        """
        try:
            # Simple implementation using LIKE - could be enhanced with fuzzy matching
            title_clean = title.strip().lower()
            
            # Search for exact matches first
            exact_matches = (
                self.db.query(Paper)
                .filter(Paper.title.ilike(f"%{title_clean}%"))
                .limit(5)
                .all()
            )
            
            return exact_matches
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

    def get_download_stats_by_journal(self) -> Dict[str, int]:
        """
        Get the count of downloaded papers grouped by journal.
        
        Returns:
            A dictionary with journal names as keys and paper counts as values.
        """
        try:
            results = (
                self.db.query(
                    Paper.journal,
                    func.count(Paper.id)
                )
                .filter(Paper.pdf_path.isnot(None))
                .group_by(Paper.journal)
                .order_by(func.count(Paper.id).desc())
                .all()
            )
            return {journal: count for journal, count in results if journal}
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
