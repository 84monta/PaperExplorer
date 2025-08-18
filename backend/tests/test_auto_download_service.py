"""
Tests for AutoDownloadService
"""
import pytest
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime, date, timedelta
from sqlalchemy.orm import Session
from backend.app.services.auto_download_service import AutoDownloadService
from backend.app.schemas.settings import AutoDownloadConfig


@pytest.fixture
def mock_db():
    """Mock database session."""
    return Mock(spec=Session)


@pytest.fixture
def auto_download_service(mock_db):
    """Create AutoDownloadService instance with mocked dependencies."""
    with patch('backend.app.services.auto_download_service.PaperRepository') as mock_paper_repo:
        with patch('backend.app.services.auto_download_service.SearchService') as mock_search_service:
            with patch('backend.app.services.auto_download_service.PaperService') as mock_paper_service:
                with patch('backend.app.services.auto_download_service.SettingsService') as mock_settings_service:
                    service = AutoDownloadService(mock_db)
                    service.paper_repository = mock_paper_repo.return_value
                    service.search_service = mock_search_service.return_value
                    service.paper_service = mock_paper_service.return_value
                    service.settings_service = mock_settings_service.return_value
                    return service


class TestAutoDownloadService:
    """Test cases for AutoDownloadService."""
    
    @pytest.mark.asyncio
    async def test_start_auto_download_disabled(self, auto_download_service):
        """Test auto download when disabled in settings."""
        # Mock settings with auto download disabled
        mock_config = Mock()
        mock_config.auto_download = AutoDownloadConfig(enabled=False)
        auto_download_service.settings_service.get_app_config.return_value = mock_config
        
        result = await auto_download_service.start_auto_download()
        
        assert result["success"] is False
        assert "disabled" in result["message"]
        assert result["papers_found"] == 0
        assert result["papers_downloaded"] == 0
    
    @pytest.mark.asyncio
    async def test_start_auto_download_no_papers_found(self, auto_download_service):
        """Test auto download when no papers are found."""
        # Mock settings with auto download enabled
        mock_config = Mock()
        mock_config.auto_download = AutoDownloadConfig(
            enabled=True,
            categories=["cs.AI"],
            journals=["Nature"],
            days_back=3
        )
        auto_download_service.settings_service.get_app_config.return_value = mock_config
        
        # Mock search service to return no papers
        auto_download_service.search_service.search_papers = AsyncMock(return_value={"papers": []})
        
        result = await auto_download_service.start_auto_download()
        
        assert result["success"] is True
        assert "No new papers found" in result["message"]
        assert result["papers_found"] == 0
        assert result["papers_downloaded"] == 0
    
    @pytest.mark.asyncio
    async def test_start_auto_download_success(self, auto_download_service):
        """Test successful auto download."""
        # Mock settings
        mock_config = Mock()
        mock_config.auto_download = AutoDownloadConfig(
            enabled=True,
            categories=["cs.AI"],
            journals=["Nature"],
            days_back=3
        )
        auto_download_service.settings_service.get_app_config.return_value = mock_config
        
        # Mock search results
        mock_papers = [
            {
                "title": "Test Paper 1",
                "authors": "Author 1",
                "abstract": "Abstract 1",
                "arxiv_id": "2024.0001"
            },
            {
                "title": "Test Paper 2", 
                "authors": "Author 2",
                "abstract": "Abstract 2",
                "pubmed_id": "12345"
            }
        ]
        auto_download_service.search_service.search_papers = AsyncMock(
            return_value={"papers": mock_papers}
        )
        
        # Mock paper repository to return no existing papers
        auto_download_service.paper_repository.get_by_arxiv_id.return_value = None
        auto_download_service.paper_repository.get_by_pubmed_id.return_value = None
        auto_download_service.paper_repository.search_by_title.return_value = []
        
        # Mock paper service
        mock_created_paper = Mock()
        mock_created_paper.id = 1
        mock_created_paper.title = "Test Paper 1"
        auto_download_service.paper_service.create_paper_from_search_result.return_value = mock_created_paper
        auto_download_service.paper_service.download_papers = AsyncMock(
            return_value={"success": True, "message": "Downloaded successfully"}
        )
        
        result = await auto_download_service.start_auto_download()
        
        assert result["success"] is True
        assert "completed" in result["message"]
        assert result["papers_found"] == 2
        assert result["papers_downloaded"] == 2
    
    @pytest.mark.asyncio
    async def test_start_auto_download_all_papers_exist(self, auto_download_service):
        """Test auto download when all papers already exist."""
        # Mock settings
        mock_config = Mock()
        mock_config.auto_download = AutoDownloadConfig(
            enabled=True,
            categories=["cs.AI"],
            journals=[],
            days_back=3
        )
        auto_download_service.settings_service.get_app_config.return_value = mock_config
        
        # Mock search results
        mock_papers = [
            {
                "title": "Existing Paper",
                "authors": "Author 1",
                "arxiv_id": "2024.0001"
            }
        ]
        auto_download_service.search_service.search_papers = AsyncMock(
            return_value={"papers": mock_papers}
        )
        
        # Mock paper repository to return existing paper
        mock_existing_paper = Mock()
        auto_download_service.paper_repository.get_by_arxiv_id.return_value = mock_existing_paper
        
        result = await auto_download_service.start_auto_download()
        
        assert result["success"] is True
        assert "already downloaded" in result["message"]
        assert result["papers_found"] == 1
        assert result["papers_downloaded"] == 0
    
    def test_remove_duplicates(self, auto_download_service):
        """Test duplicate removal functionality."""
        papers = [
            {"title": "Test Paper", "authors": "Author 1"},
            {"title": "Test Paper", "authors": "Author 2"},  # Duplicate title
            {"title": "Different Paper", "authors": "Author 3"},
            {"title": "test paper", "authors": "Author 4"},  # Case insensitive duplicate
        ]
        
        unique_papers = auto_download_service._remove_duplicates(papers)
        
        assert len(unique_papers) == 2
        assert unique_papers[0]["title"] == "Test Paper"
        assert unique_papers[1]["title"] == "Different Paper"
    
    @pytest.mark.asyncio
    async def test_filter_new_papers(self, auto_download_service):
        """Test filtering of new papers."""
        papers = [
            {"title": "New Paper", "authors": "Author 1"},
            {"title": "Existing Paper", "authors": "Author 2", "arxiv_id": "2024.0001"}
        ]
        
        # Mock repository to return existing paper for second one
        def mock_get_by_arxiv_id(arxiv_id):
            if arxiv_id == "2024.0001":
                return Mock()  # Existing paper
            return None
        
        auto_download_service.paper_repository.get_by_arxiv_id.side_effect = mock_get_by_arxiv_id
        auto_download_service.paper_repository.get_by_pubmed_id.return_value = None
        auto_download_service.paper_repository.search_by_title.return_value = []
        
        new_papers = await auto_download_service._filter_new_papers(papers)
        
        assert len(new_papers) == 1
        assert new_papers[0]["title"] == "New Paper"
    
    @pytest.mark.asyncio
    async def test_download_papers(self, auto_download_service):
        """Test paper download functionality."""
        papers = [
            {"title": "Paper 1", "authors": "Author 1"},
            {"title": "Paper 2", "authors": "Author 2"}
        ]
        
        # Mock paper service
        mock_paper1 = Mock()
        mock_paper1.id = 1
        mock_paper1.title = "Paper 1"
        
        mock_paper2 = Mock()
        mock_paper2.id = 2
        mock_paper2.title = "Paper 2"
        
        auto_download_service.paper_service.create_paper_from_search_result.side_effect = [
            mock_paper1, mock_paper2
        ]
        
        auto_download_service.paper_service.download_papers = AsyncMock(
            return_value={"success": True, "message": "Downloaded"}
        )
        
        results = await auto_download_service._download_papers(papers)
        
        assert len(results) == 2
        assert all(result["success"] for result in results)
        assert results[0]["paper_title"] == "Paper 1"
        assert results[1]["paper_title"] == "Paper 2"
    
    @pytest.mark.asyncio
    async def test_download_papers_with_failures(self, auto_download_service):
        """Test paper download with some failures."""
        papers = [
            {"title": "Success Paper", "authors": "Author 1"},
            {"title": "Fail Paper", "authors": "Author 2"}
        ]
        
        # Mock paper service - first succeeds, second fails to create
        mock_paper = Mock()
        mock_paper.id = 1
        mock_paper.title = "Success Paper"
        
        auto_download_service.paper_service.create_paper_from_search_result.side_effect = [
            mock_paper, None  # Second paper creation fails
        ]
        
        auto_download_service.paper_service.download_papers = AsyncMock(
            return_value={"success": True, "message": "Downloaded"}
        )
        
        results = await auto_download_service._download_papers(papers)
        
        assert len(results) == 2
        assert results[0]["success"] is True
        assert results[1]["success"] is False
        assert "Failed to create paper record" in results[1]["error"]
    
    def test_get_auto_download_status(self, auto_download_service):
        """Test getting auto download status."""
        # Mock settings
        mock_config = Mock()
        mock_config.auto_download = AutoDownloadConfig(
            enabled=True,
            categories=["cs.AI", "cs.LG"],
            journals=["Nature", "Science"],
            days_back=7
        )
        auto_download_service.settings_service.get_app_config.return_value = mock_config
        auto_download_service._running = False
        
        status = auto_download_service.get_auto_download_status()
        
        assert status["enabled"] is True
        assert status["running"] is False
        assert status["categories"] == ["cs.AI", "cs.LG"]
        assert status["journals"] == ["Nature", "Science"]
        assert status["days_back"] == 7
    
    @pytest.mark.asyncio
    async def test_test_auto_download_config(self, auto_download_service):
        """Test auto download configuration testing."""
        # Mock settings
        mock_config = Mock()
        mock_config.auto_download = AutoDownloadConfig(
            enabled=True,
            categories=["cs.AI", "cs.LG"],
            journals=["Nature"],
            days_back=3
        )
        auto_download_service.settings_service.get_app_config.return_value = mock_config
        
        # Mock search results
        mock_papers = [
            {"title": "Test Paper 1", "authors": "Author 1"},
            {"title": "Test Paper 2", "authors": "Author 2"}
        ]
        auto_download_service.search_service.search_papers = AsyncMock(
            return_value={"papers": mock_papers}
        )
        
        # Mock filter to return 1 new paper
        auto_download_service.paper_repository.get_by_arxiv_id.return_value = None
        auto_download_service.paper_repository.get_by_pubmed_id.return_value = None
        auto_download_service.paper_repository.search_by_title.return_value = []
        
        result = await auto_download_service.test_auto_download_config()
        
        assert result["success"] is True
        assert "Configuration test completed" in result["message"]
        assert result["total_papers_found"] == 2
        assert result["new_papers_found"] == 2
        assert "date_range" in result
    
    @pytest.mark.asyncio
    async def test_test_auto_download_config_disabled(self, auto_download_service):
        """Test configuration test when auto download is disabled."""
        # Mock settings with disabled auto download
        mock_config = Mock()
        mock_config.auto_download = AutoDownloadConfig(enabled=False)
        auto_download_service.settings_service.get_app_config.return_value = mock_config
        
        result = await auto_download_service.test_auto_download_config()
        
        assert result["success"] is False
        assert "disabled" in result["message"]
    
    @pytest.mark.asyncio
    async def test_start_auto_download_error_handling(self, auto_download_service):
        """Test error handling in auto download."""
        # Mock settings
        mock_config = Mock()
        mock_config.auto_download = AutoDownloadConfig(
            enabled=True,
            categories=["cs.AI"],
            journals=[],
            days_back=3
        )
        auto_download_service.settings_service.get_app_config.return_value = mock_config
        
        # Mock search service to raise exception
        auto_download_service.search_service.search_papers = AsyncMock(
            side_effect=Exception("Search failed")
        )
        
        result = await auto_download_service.start_auto_download()
        
        assert result["success"] is False
        assert "Auto download failed" in result["message"]
        assert "Search failed" in result["error"]
    
    @pytest.mark.asyncio
    async def test_search_papers_by_categories(self, auto_download_service):
        """Test searching papers by categories."""
        categories = ["cs.AI", "cs.LG"]
        journals = []
        start_date = date.today() - timedelta(days=3)
        end_date = date.today()
        
        # Mock search service
        auto_download_service.search_service.search_papers = AsyncMock(
            return_value={"papers": [{"title": "Test Paper"}]}
        )
        
        papers = await auto_download_service._search_papers(
            categories, journals, start_date, end_date
        )
        
        # Should be called twice (once for each category)
        assert auto_download_service.search_service.search_papers.call_count == 2
        assert len(papers) == 2  # One paper per category call
    
    @pytest.mark.asyncio
    async def test_search_papers_by_journals(self, auto_download_service):
        """Test searching papers by journals."""
        categories = []
        journals = ["Nature", "Science"]
        start_date = date.today() - timedelta(days=3)
        end_date = date.today()
        
        # Mock search service
        auto_download_service.search_service.search_papers = AsyncMock(
            return_value={"papers": [{"title": "Test Paper"}]}
        )
        
        papers = await auto_download_service._search_papers(
            categories, journals, start_date, end_date
        )
        
        # Should be called twice (once for each journal)
        assert auto_download_service.search_service.search_papers.call_count == 2
        assert len(papers) == 2  # One paper per journal call