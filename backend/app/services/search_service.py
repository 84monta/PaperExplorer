"""
Integrated search service that combines Arxiv and PubMed searches.
"""
import asyncio
import logging
from datetime import date
from typing import List, Optional, Dict, Any
from .arxiv_service import ArxivService
from .pubmed_service import PubMedService
from ..schemas.paper import PaperSearchResult, PaperSearchRequest

# Configure logging
logger = logging.getLogger(__name__)


class SearchService:
    """Integrated search service for multiple academic databases."""
    
    def __init__(self, pubmed_email: str = "paper.explorer.user@example.com"):
        """
        Initialize search service with all providers.
        
        Args:
            pubmed_email: Email for PubMed API access
        """
        self.arxiv_service = ArxivService()
        self.pubmed_service = PubMedService(email=pubmed_email)
    
    async def search_papers(
        self,
        request: PaperSearchRequest
    ) -> Dict[str, Any]:
        """
        Search papers across multiple sources.
        
        Args:
            request: Search request parameters
            
        Returns:
            Dictionary containing search results and metadata
        """
        query = request.keywords
        start_date = request.start_date
        end_date = request.end_date
        sources = request.sources
        # Enforce a hard limit of 100 results
        max_results = min(request.max_results, 100)
        truncated = False
        status_message = None

        if sources is None:
            sources = ["arxiv", "pubmed"]
        
        if not query or not query.strip():
            raise ValueError("Search query cannot be empty")
        
        # Prepare search tasks
        search_tasks = []
        sources_to_search = []
        
        # Split max_results between sources
        results_per_source = max(1, max_results // len(sources))
        
        if "arxiv" in sources:
            search_tasks.append(
                self._search_arxiv_safe(query, start_date, end_date, results_per_source)
            )
            sources_to_search.append("arxiv")
        
        if "pubmed" in sources:
            search_tasks.append(
                self._search_pubmed_safe(query, start_date, end_date, results_per_source)
            )
            sources_to_search.append("pubmed")
        
        if not search_tasks:
            raise ValueError("No valid search sources specified")
        
        # Execute searches concurrently with a 30-second timeout
        import time
        start_time = time.time()
        search_results = []
        
        try:
            logger.info(f"Starting search for {sources_to_search}")
            search_results = await asyncio.wait_for(
                asyncio.gather(*search_tasks, return_exceptions=True),
                timeout=30.0
            )
            logger.info(f"Search completed for {sources_to_search}")
        except asyncio.TimeoutError:
            status_message = "Search timed out after 30 seconds."
            logger.warning(status_message)
            return {
                "papers": [],
                "total_count": 0,
                "search_time": 30.0,
                "sources_searched": [],
                "failed_sources": sources_to_search,
                "query": query,
                "truncated": False,
                "status_message": status_message
            }

        search_time = time.time() - start_time
        
        # Combine results and handle errors
        all_papers = []
        successful_sources = []
        failed_sources = []
        
        logger.debug(f"Search results received: {search_results}")
        for i, result in enumerate(search_results):
            source = sources_to_search[i]
            logger.info(f"Processing result for source: {source}. Type: {type(result)}")
            
            if isinstance(result, Exception):
                error_message = f"Failed to retrieve data from {source}"
                logger.error(f"{error_message}. Exception: {result}", exc_info=True)
                failed_sources.append({
                    "source": source,
                    "error": f"{error_message}: {type(result).__name__}"
                })
            elif result is None:
                error_message = f"Received no result from {source} (None)"
                logger.warning(error_message)
                failed_sources.append({
                    "source": source,
                    "error": error_message
                })
            else:
                logger.info(f"Successfully retrieved {len(result)} papers from {source}")
                all_papers.extend(result)
                successful_sources.append(source)
        
        # Remove duplicates based on title similarity
        unique_papers = self._remove_duplicates(all_papers)
        
        # Sort by publication date (newest first)
        unique_papers.sort(
            key=lambda p: p.published_date or date.min,
            reverse=True
        )
        
        # Limit total results and set truncated flag
        if len(unique_papers) > max_results:
            unique_papers = unique_papers[:max_results]
            truncated = True
            status_message = f"Search results were truncated to the first {max_results} items."
        
        logger.info(f"Returning search results. Failed sources: {failed_sources}")
        return {
            "papers": unique_papers,
            "total_count": len(unique_papers),
            "search_time": round(search_time, 2),
            "sources_searched": successful_sources,
            "failed_sources": failed_sources,
            "query": query,
            "truncated": truncated,
            "status_message": status_message
        }
    
    async def _search_arxiv_safe(
        self,
        query: str,
        start_date: Optional[date],
        end_date: Optional[date],
        max_results: int
    ) -> List[PaperSearchResult]:
        """
        Safe wrapper for Arxiv search with error handling.
        """
        try:
            logger.info(f"Searching Arxiv with query: '{query}'")
            result = await self.arxiv_service.search_papers(
                query=query,
                start_date=start_date,
                end_date=end_date,
                max_results=max_results
            )
            logger.info(f"Arxiv search returned {len(result) if result else 'None'} results.")
            return result
        except Exception as e:
            logger.error("Arxiv search failed with an exception", exc_info=True)
            raise Exception("Arxiv search encountered an unhandled error") from e
    
    async def _search_pubmed_safe(
        self,
        query: str,
        start_date: Optional[date],
        end_date: Optional[date],
        max_results: int
    ) -> List[PaperSearchResult]:
        """
        Safe wrapper for PubMed search with error handling.
        """
        try:
            logger.info(f"Searching PubMed with query: '{query}'")
            result = await self.pubmed_service.search_papers(
                query=query,
                start_date=start_date,
                end_date=end_date,
                max_results=max_results
            )
            logger.info(f"PubMed search returned {len(result) if result else 'None'} results.")
            return result
        except Exception as e:
            logger.error("PubMed search failed with an exception", exc_info=True)
            raise Exception("PubMed search encountered an unhandled error") from e
    
    def _remove_duplicates(self, papers: List[PaperSearchResult]) -> List[PaperSearchResult]:
        """
        Remove duplicate papers based on title similarity.
        
        Args:
            papers: List of paper search results
            
        Returns:
            List with duplicates removed
        """
        if not papers:
            return papers
        
        unique_papers = []
        seen_titles = set()
        
        for paper in papers:
            # Normalize title for comparison
            normalized_title = self._normalize_title(paper.title)
            
            if normalized_title not in seen_titles:
                seen_titles.add(normalized_title)
                unique_papers.append(paper)
        
        return unique_papers
    
    def _normalize_title(self, title: str) -> str:
        """
        Normalize title for duplicate detection.
        
        Args:
            title: Original title
            
        Returns:
            Normalized title for comparison
        """
        # Convert to lowercase and remove extra whitespace
        normalized = " ".join(title.lower().split())
        
        # Remove common punctuation
        for char in ".,:;!?()[]{}\"'":
            normalized = normalized.replace(char, "")
        
        return normalized.strip()
    
    async def get_available_sources(self) -> List[str]:
        """
        Get list of available search sources.
        
        Returns:
            List of available source names
        """
        return ["arxiv", "pubmed"]
    
    async def test_source_connection(self, source: str) -> Dict[str, Any]:
        """
        Test connection to a specific search source.
        
        Args:
            source: Source name to test
            
        Returns:
            Connection test results
        """
        try:
            if source == "arxiv":
                # Test with a simple search
                results = await self.arxiv_service.search_papers(
                    query="machine learning",
                    max_results=1
                )
                return {
                    "source": source,
                    "status": "success",
                    "message": f"Successfully retrieved {len(results)} test results"
                }
            
            elif source == "pubmed":
                # Test with a simple search
                results = await self.pubmed_service.search_papers(
                    query="machine learning",
                    max_results=1
                )
                return {
                    "source": source,
                    "status": "success",
                    "message": f"Successfully retrieved {len(results)} test results"
                }
            
            else:
                return {
                    "source": source,
                    "status": "error",
                    "message": f"Unknown source: {source}"
                }
        
        except Exception as e:
            logger.error(f"Connection test for source '{source}' failed", exc_info=True)
            return {
                "source": source,
                "status": "error",
                "message": f"Connection test failed: {str(e)}"
            }
