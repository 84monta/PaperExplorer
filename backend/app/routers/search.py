"""
Search API router for external paper databases
"""

from typing import List, Optional, Dict, Any
from datetime import date
from fastapi import APIRouter, HTTPException, Query, Depends
from pydantic import BaseModel, Field, validator

from ..schemas.paper import PaperSearchResult
from ..services.search_service import SearchService
from ..services.arxiv_service import ArxivService
from ..services.pubmed_service import PubMedService

router = APIRouter()


class SearchRequest(BaseModel):
    """Search request model"""
    keywords: str = Field(..., min_length=1, max_length=500, description="Search keywords")
    start_date: Optional[date] = Field(None, description="Start date for search")
    end_date: Optional[date] = Field(None, description="End date for search")
    sources: List[str] = Field(default=["arxiv", "pubmed"], description="Sources to search")
    max_results: int = Field(default=100, ge=1, le=1000, description="Maximum results to return")
    
    @validator('end_date')
    def validate_date_range(cls, v, values):
        """Ensure end_date is after start_date."""
        start_date = values.get('start_date')
        if start_date and v and v < start_date:
            raise ValueError('end_date must be after start_date')
        return v
    
    @validator('sources')
    def validate_sources(cls, v):
        """Validate search sources."""
        valid_sources = {"arxiv", "pubmed"}
        invalid_sources = set(v) - valid_sources
        if invalid_sources:
            raise ValueError(f'Invalid sources: {invalid_sources}. Valid sources: {valid_sources}')
        return v


class SearchResponse(BaseModel):
    """Search response model"""
    papers: List[PaperSearchResult]
    total_count: int
    search_time: float
    sources_searched: List[str]
    failed_sources: List[Dict[str, str]]
    query: str
    date_range: Dict[str, Optional[date]]


def get_search_service() -> SearchService:
    """Dependency to get search service instance."""
    return SearchService()


def get_arxiv_service() -> ArxivService:
    """Dependency to get Arxiv service instance."""
    return ArxivService()


def get_pubmed_service() -> PubMedService:
    """Dependency to get PubMed service instance."""
    return PubMedService()


@router.post("/", response_model=SearchResponse)
async def search_papers(
    search_request: SearchRequest,
    search_service: SearchService = Depends(get_search_service)
):
    """
    Search papers from external databases (Arxiv, PubMed)
    
    This endpoint performs an integrated search across multiple academic databases
    and returns normalized results with duplicate removal.
    """
    try:
        if not search_request.keywords.strip():
            raise HTTPException(
                status_code=400,
                detail="Search keywords cannot be empty"
            )
        
        result = await search_service.search_papers(
            query=search_request.keywords,
            start_date=search_request.start_date,
            end_date=search_request.end_date,
            sources=search_request.sources,
            max_results=search_request.max_results
        )
        
        return SearchResponse(**result)
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Search failed: {str(e)}"
        )


@router.get("/arxiv", response_model=List[PaperSearchResult])
async def search_arxiv(
    keywords: str = Query(..., description="Search keywords"),
    start_date: Optional[date] = Query(None, description="Start date for search"),
    end_date: Optional[date] = Query(None, description="End date for search"),
    max_results: int = Query(100, ge=1, le=1000, description="Maximum results to return"),
    arxiv_service: ArxivService = Depends(get_arxiv_service)
):
    """
    Search papers from Arxiv only
    
    This endpoint searches only the Arxiv database and returns raw results
    without integration with other sources.
    """
    try:
        if not keywords.strip():
            raise HTTPException(
                status_code=400,
                detail="Search keywords cannot be empty"
            )
        
        if start_date and end_date and end_date < start_date:
            raise HTTPException(
                status_code=400,
                detail="end_date must be after start_date"
            )
        
        results = await arxiv_service.search_papers(
            query=keywords,
            start_date=start_date,
            end_date=end_date,
            max_results=max_results
        )
        
        return results
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Arxiv search failed: {str(e)}"
        )


@router.get("/pubmed", response_model=List[PaperSearchResult])
async def search_pubmed(
    keywords: str = Query(..., description="Search keywords"),
    start_date: Optional[date] = Query(None, description="Start date for search"),
    end_date: Optional[date] = Query(None, description="End date for search"),
    max_results: int = Query(100, ge=1, le=1000, description="Maximum results to return"),
    pubmed_service: PubMedService = Depends(get_pubmed_service)
):
    """
    Search papers from PubMed only
    
    This endpoint searches only the PubMed database and returns raw results
    without integration with other sources.
    """
    try:
        if not keywords.strip():
            raise HTTPException(
                status_code=400,
                detail="Search keywords cannot be empty"
            )
        
        if start_date and end_date and end_date < start_date:
            raise HTTPException(
                status_code=400,
                detail="end_date must be after start_date"
            )
        
        results = await pubmed_service.search_papers(
            query=keywords,
            start_date=start_date,
            end_date=end_date,
            max_results=max_results
        )
        
        return results
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"PubMed search failed: {str(e)}"
        )


@router.get("/sources", response_model=List[str])
async def get_available_sources(
    search_service: SearchService = Depends(get_search_service)
):
    """
    Get list of available search sources
    """
    try:
        sources = await search_service.get_available_sources()
        return sources
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get sources: {str(e)}"
        )


@router.get("/test/{source}")
async def test_source_connection(
    source: str,
    search_service: SearchService = Depends(get_search_service)
):
    """
    Test connection to a specific search source
    """
    try:
        result = await search_service.test_source_connection(source)
        
        if result["status"] == "error":
            raise HTTPException(
                status_code=503,
                detail=result["message"]
            )
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Connection test failed: {str(e)}"
        )