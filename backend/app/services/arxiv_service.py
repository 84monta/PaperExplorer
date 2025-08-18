"""
Arxiv search service implementation using arxiv-py library.
"""
import logging
import arxiv
import httpx
from datetime import datetime, date
from typing import List, Optional, Dict, Any
from ..schemas.paper import PaperSearchResult

logger = logging.getLogger(__name__)


class ArxivService:
    """Service for searching papers from Arxiv using arxiv-py library."""
    
    def __init__(self, timeout: int = 30):
        """
        Initializes the ArxivService and applies a monkey patch to use httpx for requests.
        
        Args:
            timeout: Timeout for HTTP requests in seconds.
        """
        self.client = arxiv.Client()
        
        # Monkey patch arxiv.Client._get_page to use httpx with a timeout
        def _get_page_with_httpx(url: str, params: Dict[str, Any] = None) -> bytes:
            try:
                with httpx.Client() as client:
                    response = client.get(url, params=params, timeout=timeout)
                    response.raise_for_status()
                    return response.content
            except httpx.RequestError as e:
                raise ConnectionError(f"Failed to fetch data from {url}: {e}") from e

        self.client._get_page = _get_page_with_httpx
    
    async def search_papers(
        self,
        query: str,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        max_results: int = 100
    ) -> List[PaperSearchResult]:
        """
        Search papers from Arxiv with keyword and date range filtering.
        
        Args:
            query: Search keywords
            start_date: Start date for filtering (optional)
            end_date: End date for filtering (optional)
            max_results: Maximum number of results to return
            
        Returns:
            List of normalized paper search results
        """
        results = []
        try:
            # Build search query
            search_query = self._build_search_query(query, start_date, end_date)
            
            # Create search object
            search = arxiv.Search(
                query=search_query,
                max_results=max_results,
                sort_by=arxiv.SortCriterion.SubmittedDate,
                sort_order=arxiv.SortOrder.Descending
            )
            
            # Execute search and parse results
            for paper in self.client.results(search):
                normalized_paper = self._normalize_paper(paper)
                
                # Apply date filtering if specified (arxiv query might not filter perfectly)
                if self._is_within_date_range(normalized_paper.published_date, start_date, end_date):
                    results.append(normalized_paper)
            
            return results
            
        except Exception as e:
            logger.error(f"Arxiv search failed for query '{query}': {e}", exc_info=True)
            # In case of an error, return an empty list to avoid breaking the caller
            return []
    
    def _build_search_query(
        self,
        query: str,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> str:
        """
        Build Arxiv search query string.
        
        Args:
            query: Base search keywords
            start_date: Start date for filtering
            end_date: End date for filtering
            
        Returns:
            Formatted search query string
        """
        # Handle category search separately
        if query.strip().startswith("cat:"):
            search_parts = [query]
        else:
            # Default to searching in all fields
            search_parts = [f"all:{query}"]
        
        # Add date range if specified
        if start_date or end_date:
            if start_date and end_date:
                # Format: submittedDate:[20230101 TO 20231231]
                start_str = start_date.strftime("%Y%m%d")
                end_str = end_date.strftime("%Y%m%d")
                search_parts.append(f"submittedDate:[{start_str} TO {end_str}]")
            elif start_date:
                start_str = start_date.strftime("%Y%m%d")
                search_parts.append(f"submittedDate:[{start_str} TO *]")
            elif end_date:
                end_str = end_date.strftime("%Y%m%d")
                search_parts.append(f"submittedDate:[* TO {end_str}]")
        
        return " AND ".join(search_parts)
    
    def _normalize_paper(self, paper: arxiv.Result) -> PaperSearchResult:
        """
        Normalize Arxiv paper result to common format.
        
        Args:
            paper: Arxiv paper result object
            
        Returns:
            Normalized paper search result
        """
        # Extract authors
        authors = ", ".join([author.name for author in paper.authors])
        
        # Get primary category as journal
        journal = paper.primary_category if paper.primary_category else "arXiv"
        
        # Convert published date
        published_date = paper.published.date() if paper.published else None
        
        return PaperSearchResult(
            source="arxiv",
            external_id=paper.entry_id.split("/")[-1],  # Extract ID from URL
            title=paper.title.strip(),
            authors=authors,
            journal=journal,
            published_date=published_date,
            abstract=paper.summary.strip(),
            pdf_url=paper.pdf_url,
            entry_url=paper.entry_id,
            categories=paper.categories
        )
    
    def _is_within_date_range(
        self,
        paper_date: Optional[date],
        start_date: Optional[date],
        end_date: Optional[date]
    ) -> bool:
        """
        Check if paper date is within specified range.
        
        Args:
            paper_date: Paper publication date
            start_date: Range start date
            end_date: Range end date
            
        Returns:
            True if paper is within date range
        """
        if not paper_date:
            return True  # Include papers without date
        
        if start_date and paper_date < start_date:
            return False
        
        if end_date and paper_date > end_date:
            return False
        
        return True
