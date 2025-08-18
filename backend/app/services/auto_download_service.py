"""
Service for automatic paper download functionality.
"""
import asyncio
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session

from ..repositories.paper_repository import PaperRepository
from ..services.search_service import SearchService
from ..services.paper_service import PaperService
from ..services.settings_service import SettingsService
from ..schemas.paper import PaperSearchRequest, PaperDownloadRequest, PaperSearchResult
from ..schemas.settings import AutoDownloadConfig

logger = logging.getLogger(__name__)


class AutoDownloadService:
    """Service for automatic paper download functionality."""
    
    def __init__(self, db: Session):
        self.db = db
        self.paper_repository = PaperRepository(db)
        self.search_service = SearchService(db)
        self.paper_service = PaperService(db)
        self.settings_service = SettingsService(db)
        self._running = False
        self._task = None
    
    async def start_auto_download(self) -> Dict[str, Any]:
        """
        Start automatic download process based on current settings.
        """
        try:
            app_config = self.settings_service.get_app_config()
            auto_config = app_config.auto_download
            
            if not auto_config.enabled:
                return {
                    "success": False,
                    "message": "Auto download is disabled in settings",
                    "papers_found": 0,
                    "papers_downloaded": 0
                }
            
            logger.info("Starting automatic paper download")
            
            end_date = datetime.now().date()
            start_date = end_date - timedelta(days=auto_config.days_back)
            
            search_results = await self._search_papers(
                categories=auto_config.categories,
                journals=auto_config.journals,
                start_date=start_date,
                end_date=end_date
            )
            
            if not search_results:
                return {
                    "success": True,
                    "message": "No new papers found",
                    "papers_found": 0,
                    "papers_downloaded": 0
                }
            
            new_papers = await self._filter_new_papers(search_results)
            
            if not new_papers:
                return {
                    "success": True,
                    "message": f"Found {len(search_results)} papers, but all are already downloaded",
                    "papers_found": len(search_results),
                    "papers_downloaded": 0
                }

            # Filter for papers that are actually downloadable (from arXiv)
            downloadable_papers = [p for p in new_papers if p.source == 'arxiv']
            non_downloadable_count = len(new_papers) - len(downloadable_papers)

            if not downloadable_papers:
                return {
                    "success": True,
                    "message": f"Found {len(new_papers)} new papers, but none are from a directly downloadable source (e.g., arXiv).",
                    "papers_found": len(search_results),
                    "papers_downloaded": 0
                }

            download_results = await self._download_papers(downloadable_papers)
            
            success_count = sum(1 for result in download_results if result.get("success", False))
            
            message = f"Auto download completed: {success_count}/{len(downloadable_papers)} papers downloaded successfully."
            if non_downloadable_count > 0:
                message += f" {non_downloadable_count} papers were skipped as they are not from a directly downloadable source."

            return {
                "success": True,
                "message": message,
                "papers_found": len(search_results),
                "papers_downloaded": success_count,
                "download_results": download_results
            }
            
        except Exception as e:
            logger.error(f"Auto download failed: {e}", exc_info=True)
            return {
                "success": False,
                "message": f"Auto download failed: {str(e)}",
                "papers_found": 0,
                "papers_downloaded": 0,
                "error": str(e)
            }
    
    async def _search_papers(
        self, 
        categories: List[str], 
        journals: List[str],
        start_date: datetime.date,
        end_date: datetime.date
    ) -> List[PaperSearchResult]:
        """
        Search for papers based on categories and journals.
        """
        all_papers: List[PaperSearchResult] = []
        
        if categories:
            for category in categories:
                try:
                    search_request = PaperSearchRequest(
                        keywords=f"cat:{category}",
                        start_date=start_date,
                        end_date=end_date,
                        sources=["arxiv"],
                        max_results=100
                    )
                    results = await self.search_service.search_papers(search_request)
                    if results.get("papers"):
                        all_papers.extend(results["papers"])
                        logger.info(f"Found {len(results['papers'])} papers in category {category}")
                except Exception as e:
                    logger.error(f"Failed to search category {category}: {e}")
                    continue
        
        if journals:
            for journal in journals:
                try:
                    search_request = PaperSearchRequest(
                        keywords=f'"{journal}"[Journal]',
                        start_date=start_date,
                        end_date=end_date,
                        sources=["pubmed"],
                        max_results=50
                    )
                    results = await self.search_service.search_papers(search_request)
                    if results.get("papers"):
                        all_papers.extend(results["papers"])
                        logger.info(f"Found {len(results['papers'])} papers in journal {journal}")
                except Exception as e:
                    logger.error(f"Failed to search journal {journal}: {e}")
                    continue
        
        unique_papers = self._remove_duplicates(all_papers)
        logger.info(f"Found {len(unique_papers)} unique papers after deduplication")
        
        return unique_papers
    
    def _remove_duplicates(self, papers: List[PaperSearchResult]) -> List[PaperSearchResult]:
        """
        Remove duplicate papers based on title similarity.
        """
        unique_papers: List[PaperSearchResult] = []
        seen_titles = set()
        
        for paper in papers:
            title = paper.title.lower().strip()
            if not title:
                continue
            
            title_key = "".join(title.split())
            
            if title_key not in seen_titles:
                seen_titles.add(title_key)
                unique_papers.append(paper)
        
        return unique_papers
    
    async def _filter_new_papers(self, papers: List[PaperSearchResult]) -> List[PaperSearchResult]:
        """
        Filter out papers that are already in the database and downloaded.
        Papers that exist but are not downloaded will be included.
        """
        new_papers: List[PaperSearchResult] = []
        
        for paper in papers:
            existing = None
            
            if paper.arxiv_id:
                existing = self.paper_repository.get_by_arxiv_id(paper.arxiv_id)
            
            if not existing and paper.pubmed_id:
                existing = self.paper_repository.get_by_pubmed_id(paper.pubmed_id)
            
            if not existing and paper.title:
                similar_papers = self.paper_repository.search_by_title(paper.title)
                if similar_papers:
                    existing = similar_papers[0]
            
            # If the paper does not exist, or it exists but is not downloaded, add to list.
            if not existing or not existing.is_downloaded:
                new_papers.append(paper)
        
        return new_papers
    
    async def _download_papers(self, papers: List[PaperSearchResult]) -> List[Dict[str, Any]]:
        """
        Download papers and save to database.
        """
        results = []
        
        for paper in papers:
            try:
                created_paper = self.paper_service.create_paper_from_search_result(paper)
                
                if not created_paper:
                    results.append({
                        "paper_title": paper.title or "Unknown",
                        "success": False,
                        "error": "Failed to create paper record"
                    })
                    continue
                
                download_request = PaperDownloadRequest(paper_ids=[created_paper.id])
                download_result = await self.paper_service.download_papers_batch([created_paper.id])
                
                if download_result.total_successful > 0:
                    results.append({
                        "paper_id": created_paper.id,
                        "paper_title": created_paper.title,
                        "success": True,
                        "message": "Downloaded successfully"
                    })
                    logger.info(f"Successfully downloaded: {created_paper.title}")
                else:
                    failed_download_info = download_result.failed_downloads[0] if download_result.failed_downloads else {}
                    results.append({
                        "paper_id": created_paper.id,
                        "paper_title": created_paper.title,
                        "success": False,
                        "error": failed_download_info.get("error", "Download failed")
                    })
                    logger.warning(f"Failed to download PDF for: {created_paper.title}")
                
            except Exception as e:
                logger.error(f"Error processing paper {paper.title or 'Unknown'}: {e}")
                results.append({
                    "paper_title": paper.title or "Unknown",
                    "success": False,
                    "error": str(e)
                })
        
        return results
    
    async def start_background_auto_download(self) -> None:
        """
        Start background auto download task.
        """
        if self._running:
            logger.warning("Auto download is already running")
            return
        
        self._running = True
        self._task = asyncio.create_task(self._background_auto_download_loop())
        logger.info("Background auto download started")
    
    async def stop_background_auto_download(self) -> None:
        """
        Stop background auto download task.
        """
        if not self._running:
            return
        
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        
        logger.info("Background auto download stopped")
    
    async def _background_auto_download_loop(self) -> None:
        """
        Background loop for periodic auto download.
        """
        while self._running:
            try:
                app_config = self.settings_service.get_app_config()
                auto_config = app_config.auto_download
                
                if auto_config.enabled:
                    logger.info("Running scheduled auto download")
                    result = await self.start_auto_download()
                    logger.info(f"Scheduled auto download completed: {result.get('message', 'Unknown result')}")
                
                await asyncio.sleep(24 * 60 * 60)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in background auto download: {e}")
                await asyncio.sleep(60 * 60)
    
    def get_auto_download_status(self) -> Dict[str, Any]:
        """
        Get current auto download status.
        """
        app_config = self.settings_service.get_app_config()
        auto_config = app_config.auto_download
        
        return {
            "enabled": auto_config.enabled,
            "running": self._running,
            "categories": auto_config.categories,
            "journals": auto_config.journals,
            "days_back": auto_config.days_back,
            "next_run": "24 hours" if self._running else "Not scheduled"
        }
    
    async def test_auto_download_config(self) -> Dict[str, Any]:
        """
        Test auto download configuration without actually downloading.
        """
        try:
            app_config = self.settings_service.get_app_config()
            auto_config = app_config.auto_download
            
            if not auto_config.enabled:
                return {
                    "success": False,
                    "message": "Auto download is disabled"
                }
            
            end_date = datetime.now().date()
            start_date = end_date - timedelta(days=auto_config.days_back)
            
            search_results = await self._search_papers(
                categories=auto_config.categories[:2],
                journals=auto_config.journals[:2],
                start_date=start_date,
                end_date=end_date
            )
            
            new_papers = await self._filter_new_papers(search_results)
            
            return {
                "success": True,
                "message": "Configuration test completed successfully",
                "total_papers_found": len(search_results),
                "new_papers_found": len(new_papers),
                "date_range": f"{start_date} to {end_date}",
                "categories_tested": auto_config.categories[:2],
                "journals_tested": auto_config.journals[:2]
            }
            
        except Exception as e:
            logger.error(f"Auto download config test failed: {e}")
            return {
                "success": False,
                "message": f"Configuration test failed: {str(e)}",
                "error": str(e)
            }
