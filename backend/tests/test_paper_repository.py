"""
Tests for PaperRepository
"""
import pytest
from unittest.mock import Mock, patch
from datetime import date, datetime
from sqlalchemy.exc import IntegrityError

from backend.app.repositories.paper_repository import PaperRepository
from backend.app.models.paper import Paper


@pytest.fixture
def mock_db():
    """Mock database session."""
    return Mock()


@pytest.fixture
def paper_repository(mock_db):
    """Paper repository instance with mocked database."""
    return PaperRepository(mock_db)


@pytest.fixture
def sample_paper_data():
    """Sample paper data for testing."""
    return {
        "title": "Test Paper",
        "authors": "Test Author",
        "journal": "Test Journal",
        "published_date": date(2024, 1, 1),
        "abstract": "Test abstract",
        "arxiv_id": "2401.00001",
        "pubmed_id": None
    }


@pytest.fixture
def mock_paper():
    """Mock paper object."""
    paper = Mock(spec=Paper)
    paper.id = 1
    paper.title = "Test Paper"
    paper.authors = "Test Author"
    paper.journal = "Test Journal"
    paper.published_date = date(2024, 1, 1)
    paper.abstract = "Test abstract"
    paper.abstract_ja = None
    paper.arxiv_id = "2401.00001"
    paper.pubmed_id = None
    paper.pdf_path = None
    paper.downloaded_at = None
    paper.created_at = datetime(2024, 1, 1, 10, 0, 0)
    paper.updated_at = datetime(2024, 1, 1, 10, 0, 0)
    return paper


class TestPaperRepository:
    """Test cases for PaperRepository."""

    def test_create_paper_success(self, paper_repository, mock_db, sample_paper_data):
        """Test successful paper creation."""
        mock_paper = Mock(spec=Paper)
        mock_paper.id = 1
        
        with patch('backend.app.repositories.paper_repository.Paper') as mock_paper_class:
            mock_paper_class.return_value = mock_paper
            
            result = paper_repository.create(sample_paper_data)
            
            assert result == mock_paper
            mock_db.add.assert_called_once_with(mock_paper)
            mock_db.commit.assert_called_once()
            mock_db.refresh.assert_called_once_with(mock_paper)

    def test_create_paper_integrity_error(self, paper_repository, mock_db, sample_paper_data):
        """Test paper creation with integrity error."""
        mock_db.commit.side_effect = IntegrityError("Duplicate key", None, None)
        
        with patch('backend.app.repositories.paper_repository.Paper'):
            with pytest.raises(IntegrityError):
                paper_repository.create(sample_paper_data)
            
            mock_db.rollback.assert_called_once()

    def test_get_paper_by_id_found(self, paper_repository, mock_db, mock_paper):
        """Test getting paper by ID when it exists."""
        mock_db.query.return_value.filter.return_value.first.return_value = mock_paper
        
        result = paper_repository.get(1)
        
        assert result == mock_paper
        mock_db.query.assert_called_once_with(Paper)

    def test_get_paper_by_id_not_found(self, paper_repository, mock_db):
        """Test getting paper by ID when it doesn't exist."""
        mock_db.query.return_value.filter.return_value.first.return_value = None
        
        result = paper_repository.get(999)
        
        assert result is None

    def test_get_by_external_id_arxiv(self, paper_repository, mock_db, mock_paper):
        """Test getting paper by Arxiv ID."""
        mock_db.query.return_value.filter.return_value.first.return_value = mock_paper
        
        result = paper_repository.get_by_external_id(arxiv_id="2401.00001")
        
        assert result == mock_paper

    def test_get_by_external_id_pubmed(self, paper_repository, mock_db, mock_paper):
        """Test getting paper by PubMed ID."""
        mock_db.query.return_value.filter.return_value.first.return_value = mock_paper
        
        result = paper_repository.get_by_external_id(pubmed_id="12345678")
        
        assert result == mock_paper

    def test_get_by_external_id_not_found(self, paper_repository, mock_db):
        """Test getting paper by external ID when not found."""
        mock_db.query.return_value.filter.return_value.first.return_value = None
        
        result = paper_repository.get_by_external_id(arxiv_id="nonexistent")
        
        assert result is None

    def test_update_paper_success(self, paper_repository, mock_db, mock_paper):
        """Test successful paper update."""
        mock_db.query.return_value.filter.return_value.first.return_value = mock_paper
        
        update_data = {"title": "Updated Title", "abstract_ja": "更新された要約"}
        
        result = paper_repository.update(1, update_data)
        
        assert result == mock_paper
        assert mock_paper.title == "Updated Title"
        assert mock_paper.abstract_ja == "更新された要約"
        mock_db.commit.assert_called_once()
        mock_db.refresh.assert_called_once_with(mock_paper)

    def test_update_paper_not_found(self, paper_repository, mock_db):
        """Test updating paper that doesn't exist."""
        mock_db.query.return_value.filter.return_value.first.return_value = None
        
        result = paper_repository.update(999, {"title": "Updated"})
        
        assert result is None
        mock_db.commit.assert_not_called()

    def test_delete_paper_success(self, paper_repository, mock_db, mock_paper):
        """Test successful paper deletion."""
        mock_db.query.return_value.filter.return_value.first.return_value = mock_paper
        
        result = paper_repository.delete(1)
        
        assert result is True
        mock_db.delete.assert_called_once_with(mock_paper)
        mock_db.commit.assert_called_once()

    def test_delete_paper_not_found(self, paper_repository, mock_db):
        """Test deleting paper that doesn't exist."""
        mock_db.query.return_value.filter.return_value.first.return_value = None
        
        result = paper_repository.delete(999)
        
        assert result is False
        mock_db.delete.assert_not_called()

    def test_delete_with_file_cleanup_success(self, paper_repository, mock_db, mock_paper):
        """Test successful paper deletion with file cleanup."""
        mock_paper.pdf_path = "/path/to/test.pdf"
        mock_db.query.return_value.filter.return_value.first.return_value = mock_paper
        
        with patch('os.path.exists', return_value=True):
            with patch('os.remove') as mock_remove:
                result = paper_repository.delete_with_file_cleanup(1)
                
                assert result is True
                mock_remove.assert_called_once_with("/path/to/test.pdf")
                mock_db.delete.assert_called_once_with(mock_paper)

    def test_delete_with_file_cleanup_no_file(self, paper_repository, mock_db, mock_paper):
        """Test paper deletion when no PDF file exists."""
        mock_paper.pdf_path = None
        mock_db.query.return_value.filter.return_value.first.return_value = mock_paper
        
        result = paper_repository.delete_with_file_cleanup(1)
        
        assert result is True
        mock_db.delete.assert_called_once_with(mock_paper)

    def test_search_papers_basic(self, paper_repository, mock_db, mock_paper):
        """Test basic paper search."""
        mock_db.query.return_value.offset.return_value.limit.return_value.all.return_value = [mock_paper]
        
        result = paper_repository.search_papers(skip=0, limit=10)
        
        assert result == [mock_paper]
        mock_db.query.assert_called_with(Paper)

    def test_search_papers_with_search_term(self, paper_repository, mock_db, mock_paper):
        """Test paper search with search term."""
        mock_query = Mock()
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_query
        mock_query.offset.return_value = mock_query
        mock_query.limit.return_value = mock_query
        mock_query.all.return_value = [mock_paper]
        
        result = paper_repository.search_papers(search_term="machine learning", skip=0, limit=10)
        
        assert result == [mock_paper]
        mock_query.filter.assert_called()

    def test_search_papers_with_journal_filter(self, paper_repository, mock_db, mock_paper):
        """Test paper search with journal filter."""
        mock_query = Mock()
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_query
        mock_query.offset.return_value = mock_query
        mock_query.limit.return_value = mock_query
        mock_query.all.return_value = [mock_paper]
        
        result = paper_repository.search_papers(journal="Nature", skip=0, limit=10)
        
        assert result == [mock_paper]
        mock_query.filter.assert_called()

    def test_search_papers_with_date_range(self, paper_repository, mock_db, mock_paper):
        """Test paper search with date range."""
        mock_query = Mock()
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_query
        mock_query.offset.return_value = mock_query
        mock_query.limit.return_value = mock_query
        mock_query.all.return_value = [mock_paper]
        
        start_date = date(2024, 1, 1)
        end_date = date(2024, 1, 31)
        
        result = paper_repository.search_papers(
            start_date=start_date, 
            end_date=end_date, 
            skip=0, 
            limit=10
        )
        
        assert result == [mock_paper]
        mock_query.filter.assert_called()

    def test_search_papers_downloaded_only(self, paper_repository, mock_db, mock_paper):
        """Test paper search for downloaded papers only."""
        mock_query = Mock()
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_query
        mock_query.offset.return_value = mock_query
        mock_query.limit.return_value = mock_query
        mock_query.all.return_value = [mock_paper]
        
        result = paper_repository.search_papers(downloaded_only=True, skip=0, limit=10)
        
        assert result == [mock_paper]
        mock_query.filter.assert_called()

    def test_get_downloaded_papers(self, paper_repository, mock_db, mock_paper):
        """Test getting downloaded papers."""
        mock_query = Mock()
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_query
        mock_query.offset.return_value = mock_query
        mock_query.limit.return_value = mock_query
        mock_query.all.return_value = [mock_paper]
        
        result = paper_repository.get_downloaded_papers(skip=0, limit=10)
        
        assert result == [mock_paper]
        mock_query.filter.assert_called()

    def test_get_untranslated_papers(self, paper_repository, mock_db, mock_paper):
        """Test getting untranslated papers."""
        mock_query = Mock()
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_query
        mock_query.offset.return_value = mock_query
        mock_query.limit.return_value = mock_query
        mock_query.all.return_value = [mock_paper]
        
        result = paper_repository.get_untranslated_papers(skip=0, limit=10)
        
        assert result == [mock_paper]
        mock_query.filter.assert_called()

    def test_count_untranslated_papers(self, paper_repository, mock_db):
        """Test counting untranslated papers."""
        mock_query = Mock()
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_query
        mock_query.count.return_value = 42
        
        result = paper_repository.count_untranslated_papers()
        
        assert result == 42
        mock_query.filter.assert_called()
        mock_query.count.assert_called_once()

    def test_get_paper_count(self, paper_repository, mock_db):
        """Test getting total paper count."""
        mock_db.query.return_value.count.return_value = 100
        
        # Use existing method from base repository
        result = paper_repository.count()
        
        assert result == 100
        mock_db.query.assert_called_with(Paper)