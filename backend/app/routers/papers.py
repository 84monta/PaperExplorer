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



@router.post("/", response_model=PaperResponse)
async def create_paper(
    paper: PaperCreate,
    db: Session = Depends(get_db)
):
    """
    Create a new paper in the database
    """
    try:
        paper_service = PaperService(db)
        
        # 既存の論文をチェック
        existing_paper = None
        if paper.arxiv_id:
            existing_paper = paper_service.paper_repo.get_by_arxiv_id(paper.arxiv_id)
        elif paper.pubmed_id:
            existing_paper = paper_service.paper_repo.get_by_pubmed_id(paper.pubmed_id)
        
        if existing_paper:
            # 既存の論文がある場合はそれを返す
            return PaperResponse.from_orm(existing_paper)
        
        # 新しい論文を作成
        paper_data = paper.dict()
        created_paper = paper_service.create_paper(paper_data)
        
        if not created_paper:
            raise HTTPException(status_code=500, detail="Failed to create paper")
        
        return PaperResponse.from_orm(created_paper)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create paper: {str(e)}")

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


@router.post("/download", response_model=PaperDownloadResponse)
async def download_papers(
    download_request: PaperDownloadRequest,
    db: Session = Depends(get_db)
):
    """
    Download PDFs for multiple papers.
    """
    try:
        paper_service = PaperService(db)
        result = await paper_service.download_papers_batch(download_request.paper_ids)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to download papers: {str(e)}")


# Other endpoints remain the same...
