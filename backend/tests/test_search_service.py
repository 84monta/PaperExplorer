"""
Tests for search services
"""
import pytest
from datetime import date
from unittest.mock import AsyncMock, patch

from backend.app.services.search_service import SearchService
from backend.app.services.arxiv_service import ArxivService
from backend.app.services.pubmed_service import PubMedService
from backend.app.schemas.paper import PaperSearchResult


@pytest.fixture
def search_service():
    """Create search service instance for testing."""
    return SearchService()


@pytest.fixture
def sample_arxiv_result():
    """Sample Arxiv search result."""
    return PaperSearchResult(
        source="arxiv",
        external_id="2301.00001",
        title="Test Paper from Arxiv",
        authors="John Doe, Jane Smith",
        journal="arXiv",
        published_date=date(2023, 1, 1),
        abstract="This is a test abstract from Arxiv.",
        pdf_url="https://arxiv.org/pdf/2301.00001.pdf",
        entry_url="https://arxiv.org/abs/2301.00001",
        categories=["cs.AI", "cs.LG"]
    )


@pytest.fixture
def sample_pubmed_result():
    """Sample PubMed search result."""
    return PaperSearchResult(
        source="pubmed",
        external_id="12345678",
        title="Test Paper from PubMed",
        authors="Alice Johnson, Bob Wilson",
        journal="Nature",
        published_date=date(2023, 1, 2),
        abstract="This is a test abstract from PubMed.",
        pdf_url=None,
        entry_url="https://pubmed.ncbi.nlm.nih.gov/12345678/",
        categories=None
    )


class TestSearchService:
    """Test cases for SearchService."""
    
    @pytest.mark.asyncio
    async def test_search_papers_success(self, search_service, sample_arxiv_result, sample_pubmed_result):
        """Test successful search across multiple sources."""
        with patch.object(search_service, '_search_arxiv_safe', new_callable=AsyncMock) as mock_arxiv, \
             patch.object(search_service, '_search_pubmed_safe', new_callable=AsyncMock) as mock_pubmed:
            
            mock_arxiv.return_value = [sample_arxiv_result]
            mock_pubmed.return_value = [sample_pubmed_result]
            
            result = await search_service.search_papers(
                query="machine learning",
                sources=["arxiv", "pubmed"],
                max_results=100
            )
            
            assert result["total_count"] == 2
            assert len(result["papers"]) == 2
            assert result["sources_searched"] == ["arxiv", "pubmed"]
            assert len(result["failed_sources"]) == 0
            assert result["query"] == "machine learning"
    
    @pytest.mark.asyncio
    async def test_search_papers_empty_query(self, search_service):
        """Test search with empty query."""
        with pytest.raises(ValueError, match="Search query cannot be empty"):
            await search_service.search_papers(query="")
    
    @pytest.mark.asyncio
    async def test_search_papers_with_date_range(self, search_service, sample_arxiv_result):
        """Test search with date range filtering."""
        with patch.object(search_service, '_search_arxiv_safe', new_callable=AsyncMock) as mock_arxiv:
            mock_arxiv.return_value = [sample_arxiv_result]
            
            start_date = date(2023, 1, 1)
            end_date = date(2023, 12, 31)
            
            result = await search_service.search_papers(
                query="test",
                start_date=start_date,
                end_date=end_date,
                sources=["arxiv"]
            )
            
            assert result["date_range"]["start_date"] == start_date
            assert result["date_range"]["end_date"] == end_date
    
    @pytest.mark.asyncio
    async def test_search_papers_partial_failure(self, search_service, sample_arxiv_result):
        """Test search when one source fails."""
        with patch.object(search_service, '_search_arxiv_safe', new_callable=AsyncMock) as mock_arxiv, \
             patch.object(search_service, '_search_pubmed_safe', new_callable=AsyncMock) as mock_pubmed:
            
            mock_arxiv.return_value = [sample_arxiv_result]
            mock_pubmed.side_effect = Exception("PubMed connection failed")
            
            result = await search_service.search_papers(
                query="test",
                sources=["arxiv", "pubmed"]
            )
            
            assert result["total_count"] == 1
            assert result["sources_searched"] == ["arxiv"]
            assert len(result["failed_sources"]) == 1
            assert result["failed_sources"][0]["source"] == "pubmed"
    
    def test_remove_duplicates(self, search_service):
        """Test duplicate removal functionality."""
        paper1 = PaperSearchResult(
            source="arxiv",
            external_id="1",
            title="Machine Learning in Healthcare",
            authors="Author 1",
            published_date=date(2023, 1, 1),
            abstract="Abstract 1"
        )
        
        paper2 = PaperSearchResult(
            source="pubmed",
            external_id="2",
            title="Machine Learning in Healthcare",  # Same title
            authors="Author 2",
            published_date=date(2023, 1, 2),
            abstract="Abstract 2"
        )
        
        paper3 = PaperSearchResult(
            source="arxiv",
            external_id="3",
            title="Deep Learning Applications",  # Different title
            authors="Author 3",
            published_date=date(2023, 1, 3),
            abstract="Abstract 3"
        )
        
        papers = [paper1, paper2, paper3]
        unique_papers = search_service._remove_duplicates(papers)
        
        assert len(unique_papers) == 2
        assert unique_papers[0].title == "Machine Learning in Healthcare"
        assert unique_papers[1].title == "Deep Learning Applications"
    
    def test_normalize_title(self, search_service):
        """Test title normalization for duplicate detection."""
        title1 = "Machine Learning: A Comprehensive Review"
        title2 = "machine learning a comprehensive review"
        title3 = "Machine Learning, A Comprehensive Review!"
        
        normalized1 = search_service._normalize_title(title1)
        normalized2 = search_service._normalize_title(title2)
        normalized3 = search_service._normalize_title(title3)
        
        assert normalized1 == normalized2 == normalized3
        assert normalized1 == "machine learning a comprehensive review"
    
    @pytest.mark.asyncio
    async def test_get_available_sources(self, search_service):
        """Test getting available sources."""
        sources = await search_service.get_available_sources()
        assert "arxiv" in sources
        assert "pubmed" in sources
    
    @pytest.mark.asyncio
    async def test_test_source_connection_success(self, search_service, sample_arxiv_result):
        """Test successful source connection test."""
        with patch.object(search_service.arxiv_service, 'search_papers', new_callable=AsyncMock) as mock_search:
            mock_search.return_value = [sample_arxiv_result]
            
            result = await search_service.test_source_connection("arxiv")
            
            assert result["source"] == "arxiv"
            assert result["status"] == "success"
            assert "Successfully retrieved" in result["message"]
    
    @pytest.mark.asyncio
    async def test_test_source_connection_failure(self, search_service):
        """Test failed source connection test."""
        with patch.object(search_service.arxiv_service, 'search_papers', new_callable=AsyncMock) as mock_search:
            mock_search.side_effect = Exception("Connection failed")
            
            result = await search_service.test_source_connection("arxiv")
            
            assert result["source"] == "arxiv"
            assert result["status"] == "error"
            assert "Connection failed" in result["message"]
    
    @pytest.mark.asyncio
    async def test_test_unknown_source(self, search_service):
        """Test connection test for unknown source."""
        result = await search_service.test_source_connection("unknown")
        
        assert result["source"] == "unknown"
        assert result["status"] == "error"
        assert "Unknown source" in result["message"]


class TestArxivService:
    """Test cases for ArxivService."""
    
    def test_build_search_query_basic(self):
        """Test basic search query building."""
        service = ArxivService()
        query = service._build_search_query("machine learning")
        assert query == "all:machine learning"
    
    def test_build_search_query_with_dates(self):
        """Test search query building with date range."""
        service = ArxivService()
        start_date = date(2023, 1, 1)
        end_date = date(2023, 12, 31)
        
        query = service._build_search_query("AI", start_date, end_date)
        assert "all:AI" in query
        assert "submittedDate:[20230101 TO 20231231]" in query
    
    def test_is_within_date_range(self):
        """Test date range filtering."""
        service = ArxivService()
        
        # Test paper within range
        paper_date = date(2023, 6, 15)
        start_date = date(2023, 1, 1)
        end_date = date(2023, 12, 31)
        
        assert service._is_within_date_range(paper_date, start_date, end_date) is True
        
        # Test paper outside range
        paper_date = date(2022, 6, 15)
        assert service._is_within_date_range(paper_date, start_date, end_date) is False
        
        # Test paper with no date
        assert service._is_within_date_range(None, start_date, end_date) is True


class TestPubMedService:
    """Test cases for PubMedService."""
    
    def test_build_search_query_basic(self):
        """Test basic search query building."""
        service = PubMedService()
        query = service._build_search_query("cancer")
        assert query == "(cancer)"
    
    def test_build_search_query_with_dates(self):
        """Test search query building with date range."""
        service = PubMedService()
        start_date = date(2023, 1, 1)
        end_date = date(2023, 12, 31)
        
        query = service._build_search_query("cancer", start_date, end_date)
        assert "(cancer)" in query
        assert '"2023/01/01"[Date - Publication] : "2023/12/31"[Date - Publication]' in query
    
    def test_parse_pubmed_date(self):
        """Test PubMed date parsing."""
        service = PubMedService()
        
        # Valid date
        date_info = {"Year": "2023", "Month": "6", "Day": "15"}
        parsed_date = service._parse_pubmed_date(date_info)
        assert parsed_date == date(2023, 6, 15)
        
        # Invalid date
        date_info = {"Year": "invalid"}
        parsed_date = service._parse_pubmed_date(date_info)
        assert parsed_date is None
        
        # Missing day
        date_info = {"Year": "2023", "Month": "6"}
        parsed_date = service._parse_pubmed_date(date_info)
        assert parsed_date == date(2023, 6, 1)