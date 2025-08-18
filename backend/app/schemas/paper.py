"""
Pydantic schemas for Paper model and related API operations.
"""
from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime, date


class PaperBase(BaseModel):
    """Base schema for Paper with common fields."""
    title: str = Field(..., min_length=1, max_length=1000, description="Paper title")
    authors: str = Field(..., min_length=1, description="Paper authors")
    journal: Optional[str] = Field(None, max_length=255, description="Journal name")
    published_date: date = Field(..., description="Publication date")
    abstract: str = Field(..., min_length=1, description="Paper abstract")
    abstract_ja: Optional[str] = Field(None, description="Japanese translation of abstract")


class PaperCreate(PaperBase):
    """Schema for creating a new paper."""
    arxiv_id: Optional[str] = Field(None, max_length=50, description="ArXiv ID")
    pubmed_id: Optional[str] = Field(None, max_length=50, description="PubMed ID")
    
    @validator('arxiv_id', 'pubmed_id')
    def validate_external_ids(cls, v, values):
        """Ensure at least one external ID is provided."""
        if not v and not values.get('arxiv_id') and not values.get('pubmed_id'):
            raise ValueError('At least one of external_id or pubmed_id must be provided')
        return v


class PaperUpdate(BaseModel):
    """Schema for updating an existing paper."""
    title: Optional[str] = Field(None, min_length=1, max_length=1000)
    authors: Optional[str] = Field(None, min_length=1)
    journal: Optional[str] = Field(None, max_length=255)
    published_date: Optional[date] = None
    abstract: Optional[str] = Field(None, min_length=1)
    abstract_ja: Optional[str] = None
    pdf_path: Optional[str] = Field(None, max_length=500)
    downloaded_at: Optional[datetime] = None


class PaperResponse(PaperBase):
    """Schema for paper API responses, can represent local or remote papers."""
    id: Optional[int] = None
    arxiv_id: Optional[str] = None
    pubmed_id: Optional[str] = None
    pdf_path: Optional[str] = None
    downloaded_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    is_downloaded: bool = False
    source: str
    
    class Config:
        from_attributes = True


class PaperSearchRequest(BaseModel):
    """Schema for paper search requests."""
    keywords: Optional[str] = Field(None, min_length=1, max_length=500, description="Search keywords")
    start_date: Optional[date] = Field(None, description="Search start date")
    end_date: Optional[date] = Field(None, description="Search end date")
    sources: List[str] = Field(default=["arxiv", "pubmed"], description="Search sources")
    max_results: int = Field(default=100, ge=1, le=1000, description="Maximum number of results")
    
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


class PaperSearchResponse(BaseModel):
    """Schema for paper search responses."""
    papers: List[PaperResponse]
    total_count: int
    search_time: float
    sources_searched: List[str]
    failed_sources: List[Dict[str, Any]]
    query: str
    truncated: bool
    status_message: Optional[str] = None


class PaperDownloadRequest(BaseModel):
    """Schema for paper download requests."""
    paper_ids: List[int] = Field(..., min_items=1, description="List of paper IDs to download")
    
    @validator('paper_ids')
    def validate_paper_ids(cls, v):
        """Ensure all paper IDs are positive integers."""
        if not all(isinstance(id, int) and id > 0 for id in v):
            raise ValueError('All paper IDs must be positive integers')
        return v


class PaperSearchResult(BaseModel):
    """Schema for external search results (before saving to database)."""
    title: str
    authors: str
    journal: Optional[str] = None
    published_date: Optional[date] = None
    abstract: str
    source: str = Field(..., description="Source database (arxiv, pubmed)")
    external_id: str = Field(..., description="External ID (arxiv ID or pubmed ID)")
    pdf_url: Optional[str] = Field(None, description="Direct PDF download URL")
    entry_url: Optional[str] = Field(None, description="Entry page URL")
    categories: Optional[List[str]] = Field(None, description="Paper categories/subjects")
    
    @property
    def arxiv_id(self) -> Optional[str]:
        return self.external_id if self.source == "arxiv" else None
    
    @property
    def pubmed_id(self) -> Optional[str]:
        return self.external_id if self.source == "pubmed" else None
    
    class Config:
        from_attributes = True


class PaperDownloadResponse(BaseModel):
    """Schema for paper download responses."""
    successful_downloads: List[int] = Field(description="Successfully downloaded paper IDs")
    failed_downloads: List[dict] = Field(description="Failed downloads with error messages")
    total_requested: int
    total_successful: int
    total_failed: int


class PaperTranslationRequest(BaseModel):
    """Schema for paper translation requests."""
    paper_ids: List[int] = Field(..., min_items=1, description="List of paper IDs to translate")
    
    @validator('paper_ids')
    def validate_paper_ids(cls, v):
        """Ensure all paper IDs are positive integers."""
        if not all(isinstance(id, int) and id > 0 for id in v):
            raise ValueError('All paper IDs must be positive integers')
        return v


class PaperTranslationResponse(BaseModel):
    """Schema for paper translation responses."""
    successful_translations: List[int] = Field(description="Successfully translated paper IDs")
    failed_translations: List[dict] = Field(description="Failed translations with error messages")
    total_requested: int
    total_successful: int
    total_failed: int


class TranslationStatsResponse(BaseModel):
    """Schema for translation statistics."""
    total_papers: int
    papers_with_abstracts: int
    translated_papers: int
    untranslated_papers: int
    translation_percentage: float
    cache_stats: dict


class DownloadStatsResponse(BaseModel):
    """Schema for download statistics."""
    downloaded_papers_count: int
    journal_breakdown: Dict[str, int]
    total_file_size_bytes: int
    total_file_size_mb: float
