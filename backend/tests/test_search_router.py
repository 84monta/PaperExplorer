"""
Tests for Search API router
"""
import pytest
from unittest.mock import Mock, patch, AsyncMock
from datetime import date
from fastapi.testclient import TestClient

from fastapi import FastAPI
from backend.app.routers import search


@pytest.fixture
def client():
    """Test client fixture."""
    app = FastAPI()
    app.include_router(search.router, prefix="/api/search")
    return TestClient(app)


@pytest.fixture
def sample_search_result():
    """Sample search result data."""
    return {
        "papers": [
            {
                "title": "Test Paper 1",
                "authors": "Author 1",
                "journal": "Test Journal",
                "published_date": date(2024, 1, 1),
                "abstract": "Test abstract 1",
                "arxiv_id": "2401.00001",
                "pubmed_id": None,
                "source": "arxiv"
            },
            {
                "title": "Test Paper 2",
                "authors": "Author 2",
                "journal": "Another Journal",
                "published_date": date(2024, 1, 2),
                "abstract": "Test abstract 2",
                "arxiv_id": None,
                "pubmed_id": "12345678",
                "source": "pubmed"
            }
        ],
        "total_count": 2,
        "search_time": 1.5,
        "sources_searched": ["arxiv", "pubmed"],
        "failed_sources": [],
        "query": "machine learning",
        "date_range": {"start_date": None, "end_date": None}
    }


@pytest.fixture
def mock_search_service():
    """Mock search service."""
    return Mock()


@pytest.fixture
def mock_arxiv_service():
    """Mock Arxiv service."""
    return Mock()


@pytest.fixture
def mock_pubmed_service():
    """Mock PubMed service."""
    return Mock()


class TestSearchRouter:
    """Test cases for Search API router."""

    def test_search_papers_success(self, client, mock_search_service, sample_search_result):
        """Test successful integrated paper search."""
        with patch('backend.app.routers.search.get_search_service', return_value=mock_search_service):
            mock_search_service.search_papers = AsyncMock(return_value=sample_search_result)
            
            search_data = {
                "keywords": "machine learning",
                "sources": ["arxiv", "pubmed"],
                "max_results": 100
            }
            
            response = client.post("/api/search/", json=search_data)
            
            assert response.status_code == 200
            data = response.json()
            assert data["total_count"] == 2
            assert len(data["papers"]) == 2
            assert data["query"] == "machine learning"

    def test_search_papers_empty_keywords(self, client, mock_search_service):
        """Test search with empty keywords."""
        with patch('backend.app.routers.search.get_search_service', return_value=mock_search_service):
            search_data = {
                "keywords": "",
                "sources": ["arxiv"],
                "max_results": 100
            }
            
            response = client.post("/api/search/", json=search_data)
            
            assert response.status_code == 400
            assert "cannot be empty" in response.json()["detail"]

    def test_search_papers_invalid_sources(self, client, mock_search_service):
        """Test search with invalid sources."""
        with patch('backend.app.routers.search.get_search_service', return_value=mock_search_service):
            search_data = {
                "keywords": "test",
                "sources": ["invalid_source"],
                "max_results": 100
            }
            
            response = client.post("/api/search/", json=search_data)
            
            assert response.status_code == 422  # Validation error

    def test_search_papers_invalid_date_range(self, client, mock_search_service):
        """Test search with invalid date range."""
        with patch('backend.app.routers.search.get_search_service', return_value=mock_search_service):
            search_data = {
                "keywords": "test",
                "start_date": "2024-01-10",
                "end_date": "2024-01-01",  # End before start
                "sources": ["arxiv"],
                "max_results": 100
            }
            
            response = client.post("/api/search/", json=search_data)
            
            assert response.status_code == 422  # Validation error

    def test_search_papers_with_date_range(self, client, mock_search_service, sample_search_result):
        """Test search with date range."""
        with patch('backend.app.routers.search.get_search_service', return_value=mock_search_service):
            mock_search_service.search_papers = AsyncMock(return_value=sample_search_result)
            
            search_data = {
                "keywords": "machine learning",
                "start_date": "2024-01-01",
                "end_date": "2024-01-31",
                "sources": ["arxiv", "pubmed"],
                "max_results": 50
            }
            
            response = client.post("/api/search/", json=search_data)
            
            assert response.status_code == 200
            data = response.json()
            assert data["total_count"] == 2

    def test_search_papers_service_error(self, client, mock_search_service):
        """Test search with service error."""
        with patch('backend.app.routers.search.get_search_service', return_value=mock_search_service):
            mock_search_service.search_papers = AsyncMock(side_effect=Exception("Service error"))
            
            search_data = {
                "keywords": "test",
                "sources": ["arxiv"],
                "max_results": 100
            }
            
            response = client.post("/api/search/", json=search_data)
            
            assert response.status_code == 500
            assert "Search failed" in response.json()["detail"]

    def test_search_arxiv_success(self, client, mock_arxiv_service):
        """Test successful Arxiv-only search."""
        with patch('backend.app.routers.search.get_arxiv_service', return_value=mock_arxiv_service):
            mock_results = [
                {
                    "title": "Arxiv Paper",
                    "authors": "Arxiv Author",
                    "journal": "arXiv",
                    "published_date": date(2024, 1, 1),
                    "abstract": "Arxiv abstract",
                    "arxiv_id": "2401.00001",
                    "pubmed_id": None,
                    "source": "arxiv"
                }
            ]
            mock_arxiv_service.search_papers = AsyncMock(return_value=mock_results)
            
            response = client.get("/api/search/arxiv?keywords=test&max_results=50")
            
            assert response.status_code == 200
            data = response.json()
            assert len(data) == 1
            assert data[0]["source"] == "arxiv"

    def test_search_arxiv_empty_keywords(self, client, mock_arxiv_service):
        """Test Arxiv search with empty keywords."""
        with patch('backend.app.routers.search.get_arxiv_service', return_value=mock_arxiv_service):
            response = client.get("/api/search/arxiv?keywords=&max_results=50")
            
            assert response.status_code == 400
            assert "cannot be empty" in response.json()["detail"]

    def test_search_arxiv_invalid_date_range(self, client, mock_arxiv_service):
        """Test Arxiv search with invalid date range."""
        with patch('backend.app.routers.search.get_arxiv_service', return_value=mock_arxiv_service):
            response = client.get(
                "/api/search/arxiv?keywords=test&start_date=2024-01-10&end_date=2024-01-01"
            )
            
            assert response.status_code == 400
            assert "end_date must be after start_date" in response.json()["detail"]

    def test_search_arxiv_with_date_range(self, client, mock_arxiv_service):
        """Test Arxiv search with valid date range."""
        with patch('backend.app.routers.search.get_arxiv_service', return_value=mock_arxiv_service):
            mock_arxiv_service.search_papers = AsyncMock(return_value=[])
            
            response = client.get(
                "/api/search/arxiv?keywords=test&start_date=2024-01-01&end_date=2024-01-31&max_results=50"
            )
            
            assert response.status_code == 200
            data = response.json()
            assert isinstance(data, list)

    def test_search_arxiv_service_error(self, client, mock_arxiv_service):
        """Test Arxiv search with service error."""
        with patch('backend.app.routers.search.get_arxiv_service', return_value=mock_arxiv_service):
            mock_arxiv_service.search_papers = AsyncMock(side_effect=Exception("Arxiv error"))
            
            response = client.get("/api/search/arxiv?keywords=test")
            
            assert response.status_code == 500
            assert "Arxiv search failed" in response.json()["detail"]

    def test_search_pubmed_success(self, client, mock_pubmed_service):
        """Test successful PubMed-only search."""
        with patch('backend.app.routers.search.get_pubmed_service', return_value=mock_pubmed_service):
            mock_results = [
                {
                    "title": "PubMed Paper",
                    "authors": "PubMed Author",
                    "journal": "Nature",
                    "published_date": date(2024, 1, 1),
                    "abstract": "PubMed abstract",
                    "arxiv_id": None,
                    "pubmed_id": "12345678",
                    "source": "pubmed"
                }
            ]
            mock_pubmed_service.search_papers = AsyncMock(return_value=mock_results)
            
            response = client.get("/api/search/pubmed?keywords=test&max_results=50")
            
            assert response.status_code == 200
            data = response.json()
            assert len(data) == 1
            assert data[0]["source"] == "pubmed"

    def test_search_pubmed_empty_keywords(self, client, mock_pubmed_service):
        """Test PubMed search with empty keywords."""
        with patch('backend.app.routers.search.get_pubmed_service', return_value=mock_pubmed_service):
            response = client.get("/api/search/pubmed?keywords=")
            
            assert response.status_code == 400
            assert "cannot be empty" in response.json()["detail"]

    def test_search_pubmed_service_error(self, client, mock_pubmed_service):
        """Test PubMed search with service error."""
        with patch('backend.app.routers.search.get_pubmed_service', return_value=mock_pubmed_service):
            mock_pubmed_service.search_papers = AsyncMock(side_effect=Exception("PubMed error"))
            
            response = client.get("/api/search/pubmed?keywords=test")
            
            assert response.status_code == 500
            assert "PubMed search failed" in response.json()["detail"]

    def test_get_available_sources(self, client, mock_search_service):
        """Test getting available search sources."""
        with patch('backend.app.routers.search.get_search_service', return_value=mock_search_service):
            mock_search_service.get_available_sources = AsyncMock(return_value=["arxiv", "pubmed"])
            
            response = client.get("/api/search/sources")
            
            assert response.status_code == 200
            data = response.json()
            assert "arxiv" in data
            assert "pubmed" in data

    def test_get_available_sources_error(self, client, mock_search_service):
        """Test getting available sources with error."""
        with patch('backend.app.routers.search.get_search_service', return_value=mock_search_service):
            mock_search_service.get_available_sources = AsyncMock(side_effect=Exception("Sources error"))
            
            response = client.get("/api/search/sources")
            
            assert response.status_code == 500
            assert "Failed to get sources" in response.json()["detail"]

    def test_test_source_connection_success(self, client, mock_search_service):
        """Test successful source connection test."""
        with patch('backend.app.routers.search.get_search_service', return_value=mock_search_service):
            mock_result = {
                "status": "success",
                "message": "Connection successful",
                "response_time": 0.5
            }
            mock_search_service.test_source_connection = AsyncMock(return_value=mock_result)
            
            response = client.get("/api/search/test/arxiv")
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "success"

    def test_test_source_connection_failure(self, client, mock_search_service):
        """Test failed source connection test."""
        with patch('backend.app.routers.search.get_search_service', return_value=mock_search_service):
            mock_result = {
                "status": "error",
                "message": "Connection failed",
                "response_time": None
            }
            mock_search_service.test_source_connection = AsyncMock(return_value=mock_result)
            
            response = client.get("/api/search/test/arxiv")
            
            assert response.status_code == 503
            assert "Connection failed" in response.json()["detail"]

    def test_test_source_connection_error(self, client, mock_search_service):
        """Test source connection test with exception."""
        with patch('backend.app.routers.search.get_search_service', return_value=mock_search_service):
            mock_search_service.test_source_connection = AsyncMock(side_effect=Exception("Test error"))
            
            response = client.get("/api/search/test/arxiv")
            
            assert response.status_code == 500
            assert "Connection test failed" in response.json()["detail"]

    def test_search_request_validation_max_results(self, client, mock_search_service):
        """Test search request validation for max_results."""
        with patch('backend.app.routers.search.get_search_service', return_value=mock_search_service):
            search_data = {
                "keywords": "test",
                "sources": ["arxiv"],
                "max_results": 2000  # Exceeds limit
            }
            
            response = client.post("/api/search/", json=search_data)
            
            assert response.status_code == 422  # Validation error

    def test_search_request_validation_keywords_length(self, client, mock_search_service):
        """Test search request validation for keywords length."""
        with patch('backend.app.routers.search.get_search_service', return_value=mock_search_service):
            search_data = {
                "keywords": "a" * 600,  # Exceeds max length
                "sources": ["arxiv"],
                "max_results": 100
            }
            
            response = client.post("/api/search/", json=search_data)
            
            assert response.status_code == 422  # Validation error

    def test_search_with_minimal_data(self, client, mock_search_service, sample_search_result):
        """Test search with minimal required data."""
        with patch('backend.app.routers.search.get_search_service', return_value=mock_search_service):
            mock_search_service.search_papers = AsyncMock(return_value=sample_search_result)
            
            search_data = {
                "keywords": "test"
            }
            
            response = client.post("/api/search/", json=search_data)
            
            assert response.status_code == 200
            data = response.json()
            assert data["total_count"] == 2