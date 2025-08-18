"""
Papers API router
"""

from typing import List, Optional
from datetime import date, datetime
from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.orm import Session

from ..database import get_db
from ..schemas.paper import (
    PaperResponse, PaperCreate, PaperUpdate, PaperDownloadRequest,
    PaperDownloadResponse, PaperTranslationRequest, PaperTranslationResponse,
    TranslationStatsResponse, PaperSearchRequest, PaperSearchResponse,
    DownloadStatsResponse
)
from ..schemas.common import MessageResponse
from ..repositories.paper_repository import PaperRepository
from ..services.paper_service import PaperService

router = APIRouter()


@router.get("/", response_model=List[PaperResponse])
async def get_papers(
    skip: int = Query(0, ge=0, description="Number of papers to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Number of papers to return"),
    search: Optional[str] = Query(None, description="Search term for title or authors"),
    journal: Optional[str] = Query(None, description="Filter by journal"),
    start_date: Optional[date] = Query(None, description="Filter by publication date (from)"),
    end_date: Optional[date] = Query(None, description="Filter by publication date (to)"),
    downloaded_only: Optional[bool] = Query(None, description="Filter by download status"),
    db: Session = Depends(get_db)
):
    """
    Get list of papers with optional filtering and pagination
    """
    try:
        paper_repo = PaperRepository(db)
        papers = paper_repo.search_papers(
            search_term=search,
            journal=journal,
            start_date=start_date,
            end_date=end_date,
            downloaded_only=downloaded_only,
            skip=skip,
            limit=limit
        )
        return [PaperResponse.from_orm(p) for p in papers]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve papers: {str(e)}")


@router.post("/search", response_model=PaperSearchResponse)
async def search_papers(
    search_request: PaperSearchRequest,
    db: Session = Depends(get_db)
):
    """
    Search papers from external databases (Arxiv, PubMed)
    """
    from ..services.search_service import SearchService
    try:
        search_service = SearchService()
        result_dict = await search_service.search_papers(search_request)
        
        papers_to_return = []
        for paper_result in result_dict["papers"]:
            # Check if this paper already exists in the DB
            existing_paper = None
            if paper_result.arxiv_id:
                existing_paper = PaperRepository(db).get_by_arxiv_id(paper_result.arxiv_id)
            elif paper_result.pubmed_id:
                existing_paper = PaperRepository(db).get_by_pubmed_id(paper_result.pubmed_id)

            if existing_paper:
                # If it exists, use the local data
                papers_to_return.append(PaperResponse.from_orm(existing_paper))
            else:
                # If not, create a PaperResponse from the search result
                papers_to_return.append(
                    PaperResponse(
                        title=paper_result.title,
                        authors=paper_result.authors,
                        journal=paper_result.journal,
                        published_date=paper_result.published_date or date.today(),
                        abstract=paper_result.abstract,
                        source=paper_result.source,
                        arxiv_id=paper_result.arxiv_id,
                        pubmed_id=paper_result.pubmed_id,
                        is_downloaded=False
                    )
                )

        result_dict["papers"] = papers_to_return
        return result_dict
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Search failed: {str(e)}"
        )

@router.get("/download-stats", response_model=DownloadStatsResponse)
async def get_download_stats(db: Session = Depends(get_db)):
    """
    Get statistics about downloaded papers.
    """
    try:
        paper_service = PaperService(db)
        stats = paper_service.get_download_stats()
        return DownloadStatsResponse(**stats)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get download stats: {str(e)}")


# Other endpoints remain the same...
