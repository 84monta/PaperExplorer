"""
Tests for Papers API router
"""
import pytest
from unittest.mock import Mock, patch, AsyncMock
from datetime import date, datetime
from fastapi.testclient import TestClient

from fastapi import FastAPI
from backend.app.routers import papers
from backend.app.database import get_db
from backend.app.schemas.paper import PaperResponse, PaperCreate, PaperUpdate


@pytest.fixture
def client():
    """Test client fixture."""
    app = FastAPI()
    app.include_router(papers.router, prefix="/api/papers")
    return TestClient(app)


@pytest.fixture
def sample_paper():
    """Sample paper data."""
    return {
        "id": 1,
        "title": "Test Paper",
        "authors": "Test Author",
        "journal": "Test Journal",
        "published_date": date(2024, 1, 1),
        "abstract": "Test abstract",
        "abstract_ja": "テスト要約",
        "arxiv_id": "2401.00001",
        "pubmed_id": None,
        "pdf_path": "/path/to/test.pdf",
        "downloaded_at": datetime(2024, 1, 1, 12, 0, 0),
        "created_at": datetime(2024, 1, 1, 10, 0, 0),
        "updated_at": datetime(2024, 1, 1, 10, 0, 0),
        "is_downloaded": True,
        "source": "arxiv"
    }


@pytest.fixture
def mock_paper_repo():
    """Mock paper repository."""
    return Mock()


@pytest.fixture
def mock_paper_service():
    """Mock paper service."""
    return Mock()


class TestPapersRouter:
    """Test cases for Papers API router."""

    def test_get_papers_success(self, client, mock_paper_repo, sample_paper):
        """Test successful papers retrieval."""
        with patch('backend.app.routers.papers.get_db') as mock_get_db:
            with patch('backend.app.routers.papers.PaperRepository') as mock_repo_class:
                mock_db = Mock()
                mock_get_db.return_value = mock_db
                mock_repo_class.return_value = mock_paper_repo
                
                # Mock paper object
                mock_paper = Mock()
                for key, value in sample_paper.items():
                    if key not in ['is_downloaded', 'source']:
                        setattr(mock_paper, key, value)
                
                mock_paper_repo.search_papers.return_value = [mock_paper]
                
                response = client.get("/api/papers/")
                
                assert response.status_code == 200
                data = response.json()
                assert len(data) == 1
                assert data[0]["title"] == "Test Paper"

    def test_get_papers_with_filters(self, client, mock_paper_repo):
        """Test papers retrieval with filters."""
        with patch('backend.app.routers.papers.get_db') as mock_get_db:
            with patch('backend.app.routers.papers.PaperRepository') as mock_repo_class:
                mock_db = Mock()
                mock_get_db.return_value = mock_db
                mock_repo_class.return_value = mock_paper_repo
                
                mock_paper_repo.search_papers.return_value = []
                
                response = client.get(
                    "/api/papers/?search=test&journal=Nature&downloaded_only=true"
                )
                
                assert response.status_code == 200
                mock_paper_repo.search_papers.assert_called_once()

    def test_get_paper_by_id_success(self, client, mock_paper_repo, sample_paper):
        """Test successful paper retrieval by ID."""
        with patch('backend.app.routers.papers.get_db') as mock_get_db:
            with patch('backend.app.routers.papers.PaperRepository') as mock_repo_class:
                mock_db = Mock()
                mock_get_db.return_value = mock_db
                mock_repo_class.return_value = mock_paper_repo
                
                # Mock paper object
                mock_paper = Mock()
                for key, value in sample_paper.items():
                    if key not in ['is_downloaded', 'source']:
                        setattr(mock_paper, key, value)
                
                mock_paper_repo.get.return_value = mock_paper
                
                response = client.get("/api/papers/1")
                
                assert response.status_code == 200
                data = response.json()
                assert data["title"] == "Test Paper"

    def test_get_paper_by_id_not_found(self, client, mock_paper_repo):
        """Test paper retrieval when paper not found."""
        with patch('backend.app.routers.papers.get_db') as mock_get_db:
            with patch('backend.app.routers.papers.PaperRepository') as mock_repo_class:
                mock_db = Mock()
                mock_get_db.return_value = mock_db
                mock_repo_class.return_value = mock_paper_repo
                
                mock_paper_repo.get.return_value = None
                
                response = client.get("/api/papers/999")
                
                assert response.status_code == 404
                assert "Paper not found" in response.json()["detail"]

    def test_create_paper_success(self, client, mock_paper_repo, sample_paper):
        """Test successful paper creation."""
        with patch('backend.app.routers.papers.get_db') as mock_get_db:
            with patch('backend.app.routers.papers.PaperRepository') as mock_repo_class:
                mock_db = Mock()
                mock_get_db.return_value = mock_db
                mock_repo_class.return_value = mock_paper_repo
                
                # Mock paper object
                mock_paper = Mock()
                for key, value in sample_paper.items():
                    if key not in ['is_downloaded', 'source']:
                        setattr(mock_paper, key, value)
                
                mock_paper_repo.get_by_external_id.return_value = None
                mock_paper_repo.create.return_value = mock_paper
                
                paper_data = {
                    "title": "New Paper",
                    "authors": "New Author",
                    "journal": "New Journal",
                    "published_date": "2024-01-01",
                    "abstract": "New abstract",
                    "arxiv_id": "2401.00002"
                }
                
                response = client.post("/api/papers/", json=paper_data)
                
                assert response.status_code == 200
                data = response.json()
                assert data["title"] == "Test Paper"

    def test_create_paper_duplicate(self, client, mock_paper_repo, sample_paper):
        """Test paper creation with duplicate external ID."""
        with patch('backend.app.routers.papers.get_db') as mock_get_db:
            with patch('backend.app.routers.papers.PaperRepository') as mock_repo_class:
                mock_db = Mock()
                mock_get_db.return_value = mock_db
                mock_repo_class.return_value = mock_paper_repo
                
                # Mock existing paper
                mock_paper = Mock()
                mock_paper_repo.get_by_external_id.return_value = mock_paper
                
                paper_data = {
                    "title": "New Paper",
                    "authors": "New Author",
                    "journal": "New Journal",
                    "published_date": "2024-01-01",
                    "abstract": "New abstract",
                    "arxiv_id": "2401.00001"
                }
                
                response = client.post("/api/papers/", json=paper_data)
                
                assert response.status_code == 409
                assert "already exists" in response.json()["detail"]

    def test_update_paper_success(self, client, mock_paper_repo, sample_paper):
        """Test successful paper update."""
        with patch('backend.app.routers.papers.get_db') as mock_get_db:
            with patch('backend.app.routers.papers.PaperRepository') as mock_repo_class:
                mock_db = Mock()
                mock_get_db.return_value = mock_db
                mock_repo_class.return_value = mock_paper_repo
                
                # Mock paper object
                mock_paper = Mock()
                for key, value in sample_paper.items():
                    if key not in ['is_downloaded', 'source']:
                        setattr(mock_paper, key, value)
                
                mock_paper_repo.get.return_value = mock_paper
                mock_paper_repo.update.return_value = mock_paper
                
                update_data = {"title": "Updated Title"}
                
                response = client.put("/api/papers/1", json=update_data)
                
                assert response.status_code == 200
                data = response.json()
                assert data["title"] == "Test Paper"

    def test_update_paper_not_found(self, client, mock_paper_repo):
        """Test paper update when paper not found."""
        with patch('backend.app.routers.papers.get_db') as mock_get_db:
            with patch('backend.app.routers.papers.PaperRepository') as mock_repo_class:
                mock_db = Mock()
                mock_get_db.return_value = mock_db
                mock_repo_class.return_value = mock_paper_repo
                
                mock_paper_repo.get.return_value = None
                
                update_data = {"title": "Updated Title"}
                
                response = client.put("/api/papers/999", json=update_data)
                
                assert response.status_code == 404
                assert "Paper not found" in response.json()["detail"]

    def test_delete_paper_success(self, client, mock_paper_repo, sample_paper):
        """Test successful paper deletion."""
        with patch('backend.app.routers.papers.get_db') as mock_get_db:
            with patch('backend.app.routers.papers.PaperRepository') as mock_repo_class:
                mock_db = Mock()
                mock_get_db.return_value = mock_db
                mock_repo_class.return_value = mock_paper_repo
                
                # Mock paper object
                mock_paper = Mock()
                mock_paper_repo.get.return_value = mock_paper
                mock_paper_repo.delete_with_file_cleanup.return_value = True
                
                response = client.delete("/api/papers/1")
                
                assert response.status_code == 200
                data = response.json()
                assert "deleted successfully" in data["message"]

    def test_delete_paper_not_found(self, client, mock_paper_repo):
        """Test paper deletion when paper not found."""
        with patch('backend.app.routers.papers.get_db') as mock_get_db:
            with patch('backend.app.routers.papers.PaperRepository') as mock_repo_class:
                mock_db = Mock()
                mock_get_db.return_value = mock_db
                mock_repo_class.return_value = mock_paper_repo
                
                mock_paper_repo.get.return_value = None
                
                response = client.delete("/api/papers/999")
                
                assert response.status_code == 404
                assert "Paper not found" in response.json()["detail"]

    def test_download_papers_success(self, client, mock_paper_service):
        """Test successful paper download."""
        with patch('backend.app.routers.papers.get_db') as mock_get_db:
            with patch('backend.app.routers.papers.PaperService') as mock_service_class:
                mock_db = Mock()
                mock_get_db.return_value = mock_db
                mock_service_class.return_value = mock_paper_service
                
                mock_result = {
                    "success_count": 2,
                    "failed_count": 0,
                    "downloaded_papers": [1, 2],
                    "failed_papers": [],
                    "message": "Downloaded 2 papers successfully"
                }
                mock_paper_service.download_papers_batch = AsyncMock(return_value=mock_result)
                
                download_data = {"paper_ids": [1, 2]}
                
                response = client.post("/api/papers/download", json=download_data)
                
                assert response.status_code == 200
                data = response.json()
                assert data["success_count"] == 2

    def test_batch_delete_papers(self, client, mock_paper_repo):
        """Test batch paper deletion."""
        with patch('backend.app.routers.papers.get_db') as mock_get_db:
            with patch('backend.app.routers.papers.PaperRepository') as mock_repo_class:
                mock_db = Mock()
                mock_get_db.return_value = mock_db
                mock_repo_class.return_value = mock_paper_repo
                
                mock_paper_repo.delete_with_file_cleanup.return_value = True
                
                response = client.delete("/api/papers/batch", json=[1, 2, 3])
                
                assert response.status_code == 200
                data = response.json()
                assert "Deleted 3 papers" in data["message"]

    def test_get_paper_stats(self, client, mock_paper_service):
        """Test getting paper statistics."""
        with patch('backend.app.routers.papers.get_db') as mock_get_db:
            with patch('backend.app.routers.papers.PaperService') as mock_service_class:
                mock_db = Mock()
                mock_get_db.return_value = mock_db
                mock_service_class.return_value = mock_paper_service
                
                mock_stats = {
                    "total_papers": 100,
                    "downloaded_papers": 50,
                    "download_percentage": 50.0
                }
                mock_paper_service.get_download_stats.return_value = mock_stats
                
                response = client.get("/api/papers/stats")
                
                assert response.status_code == 200
                data = response.json()
                assert data["total_papers"] == 100

    def test_get_paper_content(self, client, mock_paper_service):
        """Test getting paper PDF content."""
        with patch('backend.app.routers.papers.get_db') as mock_get_db:
            with patch('backend.app.routers.papers.PaperService') as mock_service_class:
                with patch('PyMuPDF.open') as mock_fitz_open:
                    mock_db = Mock()
                    mock_get_db.return_value = mock_db
                    mock_service_class.return_value = mock_paper_service
                    
                    mock_paper_service.get_paper_file_path.return_value = "/path/to/test.pdf"
                    
                    # Mock PyMuPDF document
                    mock_doc = Mock()
                    mock_page = Mock()
                    mock_page.get_text.return_value = "Test PDF content"
                    mock_doc.load_page.return_value = mock_page
                    mock_doc.__len__.return_value = 1
                    mock_fitz_open.return_value = mock_doc
                    
                    response = client.get("/api/papers/1/content")
                    
                    assert response.status_code == 200
                    data = response.json()
                    assert data["content"] == "Test PDF content"

    def test_get_paper_content_not_found(self, client, mock_paper_service):
        """Test getting paper content when PDF not found."""
        with patch('backend.app.routers.papers.get_db') as mock_get_db:
            with patch('backend.app.routers.papers.PaperService') as mock_service_class:
                mock_db = Mock()
                mock_get_db.return_value = mock_db
                mock_service_class.return_value = mock_paper_service
                
                mock_paper_service.get_paper_file_path.return_value = None
                
                response = client.get("/api/papers/1/content")
                
                assert response.status_code == 404
                assert "PDF file not found" in response.json()["detail"]

    def test_translate_papers_success(self, client, mock_paper_service):
        """Test successful paper translation."""
        with patch('backend.app.routers.papers.get_db') as mock_get_db:
            with patch('backend.app.routers.papers.PaperService') as mock_service_class:
                mock_db = Mock()
                mock_get_db.return_value = mock_db
                mock_service_class.return_value = mock_paper_service
                
                mock_result = {
                    "success_count": 2,
                    "failed_count": 0,
                    "translated_papers": [1, 2],
                    "failed_papers": [],
                    "message": "Translated 2 papers successfully"
                }
                mock_paper_service.translate_papers_batch = AsyncMock(return_value=mock_result)
                
                translation_data = {"paper_ids": [1, 2]}
                
                response = client.post("/api/papers/translate", json=translation_data)
                
                assert response.status_code == 200
                data = response.json()
                assert data["success_count"] == 2

    def test_get_translation_stats(self, client, mock_paper_repo):
        """Test getting translation statistics."""
        with patch('backend.app.routers.papers.get_db') as mock_get_db:
            with patch('backend.app.routers.papers.PaperRepository') as mock_repo_class:
                with patch('backend.app.services.translation_service.get_translation_service') as mock_get_service:
                    mock_db = Mock()
                    mock_get_db.return_value = mock_db
                    mock_repo_class.return_value = mock_paper_repo
                    
                    # Mock database queries
                    mock_query = Mock()
                    mock_db.query.return_value = mock_query
                    mock_query.count.return_value = 100
                    mock_query.filter.return_value = mock_query
                    
                    mock_paper_repo.count_untranslated_papers.return_value = 30
                    
                    # Mock translation service
                    mock_translation_service = Mock()
                    mock_translation_service.get_cache_stats.return_value = {
                        "cache_size": 50,
                        "hit_rate": 0.8
                    }
                    mock_get_service.return_value = mock_translation_service
                    
                    response = client.get("/api/papers/translation/stats")
                    
                    assert response.status_code == 200
                    data = response.json()
                    assert "total_papers" in data