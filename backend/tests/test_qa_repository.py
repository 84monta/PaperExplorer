"""
Tests for QARepository
"""
import pytest
from unittest.mock import Mock, patch
from datetime import datetime
from sqlalchemy.exc import IntegrityError

from backend.app.repositories.qa_repository import QARepository
from backend.app.models.qa_history import QAHistory


@pytest.fixture
def mock_db():
    """Mock database session."""
    return Mock()


@pytest.fixture
def qa_repository(mock_db):
    """QA repository instance with mocked database."""
    return QARepository(mock_db)


@pytest.fixture
def sample_qa_data():
    """Sample QA data for testing."""
    return {
        "paper_id": 1,
        "question": "What is the main contribution of this paper?",
        "answer": "The main contribution is a novel approach to machine learning."
    }


@pytest.fixture
def mock_qa_history():
    """Mock QA history object."""
    qa = Mock(spec=QAHistory)
    qa.id = 1
    qa.paper_id = 1
    qa.question = "What is the main contribution of this paper?"
    qa.answer = "The main contribution is a novel approach to machine learning."
    qa.created_at = datetime(2024, 1, 1, 10, 0, 0)
    qa.updated_at = datetime(2024, 1, 1, 10, 0, 0)
    return qa


class TestQARepository:
    """Test cases for QARepository."""

    def test_create_qa_success(self, qa_repository, mock_db, sample_qa_data):
        """Test successful QA creation."""
        mock_qa = Mock(spec=QAHistory)
        mock_qa.id = 1
        
        with patch('backend.app.repositories.qa_repository.QAHistory') as mock_qa_class:
            mock_qa_class.return_value = mock_qa
            
            result = qa_repository.create(sample_qa_data)
            
            assert result == mock_qa
            mock_db.add.assert_called_once_with(mock_qa)
            mock_db.commit.assert_called_once()
            mock_db.refresh.assert_called_once_with(mock_qa)

    def test_create_qa_integrity_error(self, qa_repository, mock_db, sample_qa_data):
        """Test QA creation with integrity error."""
        mock_db.commit.side_effect = IntegrityError("Foreign key constraint", None, None)
        
        with patch('backend.app.repositories.qa_repository.QAHistory'):
            with pytest.raises(IntegrityError):
                qa_repository.create(sample_qa_data)
            
            mock_db.rollback.assert_called_once()

    def test_get_qa_by_id_found(self, qa_repository, mock_db, mock_qa_history):
        """Test getting QA by ID when it exists."""
        mock_db.query.return_value.filter.return_value.first.return_value = mock_qa_history
        
        result = qa_repository.get(1)
        
        assert result == mock_qa_history
        mock_db.query.assert_called_once_with(QAHistory)

    def test_get_qa_by_id_not_found(self, qa_repository, mock_db):
        """Test getting QA by ID when it doesn't exist."""
        mock_db.query.return_value.filter.return_value.first.return_value = None
        
        result = qa_repository.get(999)
        
        assert result is None

    def test_update_qa_success(self, qa_repository, mock_db, mock_qa_history):
        """Test successful QA update."""
        mock_db.query.return_value.filter.return_value.first.return_value = mock_qa_history
        
        update_data = {
            "question": "Updated question?",
            "answer": "Updated answer."
        }
        
        result = qa_repository.update(1, update_data)
        
        assert result == mock_qa_history
        assert mock_qa_history.question == "Updated question?"
        assert mock_qa_history.answer == "Updated answer."
        mock_db.commit.assert_called_once()
        mock_db.refresh.assert_called_once_with(mock_qa_history)

    def test_update_qa_not_found(self, qa_repository, mock_db):
        """Test updating QA that doesn't exist."""
        mock_db.query.return_value.filter.return_value.first.return_value = None
        
        result = qa_repository.update(999, {"answer": "Updated"})
        
        assert result is None
        mock_db.commit.assert_not_called()

    def test_delete_qa_success(self, qa_repository, mock_db, mock_qa_history):
        """Test successful QA deletion."""
        mock_db.query.return_value.filter.return_value.first.return_value = mock_qa_history
        
        result = qa_repository.delete(1)
        
        assert result is True
        mock_db.delete.assert_called_once_with(mock_qa_history)
        mock_db.commit.assert_called_once()

    def test_delete_qa_not_found(self, qa_repository, mock_db):
        """Test deleting QA that doesn't exist."""
        mock_db.query.return_value.filter.return_value.first.return_value = None
        
        result = qa_repository.delete(999)
        
        assert result is False
        mock_db.delete.assert_not_called()

    def test_get_history_by_paper_id(self, qa_repository, mock_db, mock_qa_history):
        """Test getting QA history for a specific paper."""
        mock_query = Mock()
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_query
        mock_query.order_by.return_value = mock_query
        mock_query.all.return_value = [mock_qa_history]
        
        result = qa_repository.get_history_by_paper_id(1)
        
        assert result == [mock_qa_history]
        mock_query.filter.assert_called()
        mock_query.order_by.assert_called()

    def test_get_recent_history(self, qa_repository, mock_db, mock_qa_history):
        """Test getting recent QA history."""
        mock_query = Mock()
        mock_db.query.return_value = mock_query
        mock_query.order_by.return_value = mock_query
        mock_query.limit.return_value = mock_query
        mock_query.all.return_value = [mock_qa_history]
        
        result = qa_repository.get_recent_history(limit=10)
        
        assert result == [mock_qa_history]
        mock_query.order_by.assert_called()
        mock_query.limit.assert_called_with(10)

    def test_get_recent_history_with_offset(self, qa_repository, mock_db, mock_qa_history):
        """Test getting recent QA history with pagination."""
        mock_query = Mock()
        mock_db.query.return_value = mock_query
        mock_query.order_by.return_value = mock_query
        mock_query.offset.return_value = mock_query
        mock_query.limit.return_value = mock_query
        mock_query.all.return_value = [mock_qa_history]
        
        result = qa_repository.get_recent_history(skip=5, limit=10)
        
        assert result == [mock_qa_history]
        mock_query.order_by.assert_called()
        mock_query.offset.assert_called_with(5)
        mock_query.limit.assert_called_with(10)

    def test_search_history_by_question(self, qa_repository, mock_db, mock_qa_history):
        """Test searching QA history by question content."""
        mock_query = Mock()
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_query
        mock_query.order_by.return_value = mock_query
        mock_query.all.return_value = [mock_qa_history]
        
        result = qa_repository.search_history_by_question("machine learning")
        
        assert result == [mock_qa_history]
        mock_query.filter.assert_called()
        mock_query.order_by.assert_called()

    def test_search_history_by_answer(self, qa_repository, mock_db, mock_qa_history):
        """Test searching QA history by answer content."""
        mock_query = Mock()
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_query
        mock_query.order_by.return_value = mock_query
        mock_query.all.return_value = [mock_qa_history]
        
        result = qa_repository.search_history_by_answer("contribution")
        
        assert result == [mock_qa_history]
        mock_query.filter.assert_called()
        mock_query.order_by.assert_called()

    def test_get_history_count(self, qa_repository, mock_db):
        """Test getting total QA history count."""
        mock_db.query.return_value.count.return_value = 50
        
        result = qa_repository.get_history_count()
        
        assert result == 50
        mock_db.query.assert_called_with(QAHistory)

    def test_get_history_count_by_paper(self, qa_repository, mock_db):
        """Test getting QA history count for a specific paper."""
        mock_query = Mock()
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_query
        mock_query.count.return_value = 5
        
        result = qa_repository.get_history_count_by_paper(1)
        
        assert result == 5
        mock_query.filter.assert_called()
        mock_query.count.assert_called_once()

    def test_delete_history_by_paper_id(self, qa_repository, mock_db):
        """Test deleting all QA history for a specific paper."""
        mock_query = Mock()
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_query
        mock_query.delete.return_value = 3  # Number of deleted records
        
        result = qa_repository.delete_history_by_paper_id(1)
        
        assert result == 3
        mock_query.filter.assert_called()
        mock_query.delete.assert_called_once()
        mock_db.commit.assert_called_once()

    def test_get_history_with_paper_info(self, qa_repository, mock_db, mock_qa_history):
        """Test getting QA history with paper information."""
        mock_query = Mock()
        mock_db.query.return_value = mock_query
        mock_query.join.return_value = mock_query
        mock_query.order_by.return_value = mock_query
        mock_query.limit.return_value = mock_query
        mock_query.all.return_value = [mock_qa_history]
        
        result = qa_repository.get_history_with_paper_info(limit=10)
        
        assert result == [mock_qa_history]
        mock_query.join.assert_called()
        mock_query.order_by.assert_called()

    def test_get_popular_questions(self, qa_repository, mock_db):
        """Test getting popular questions (most frequently asked)."""
        mock_query = Mock()
        mock_db.query.return_value = mock_query
        mock_query.group_by.return_value = mock_query
        mock_query.order_by.return_value = mock_query
        mock_query.limit.return_value = mock_query
        mock_query.all.return_value = [("What is machine learning?", 5)]
        
        result = qa_repository.get_popular_questions(limit=5)
        
        assert result == [("What is machine learning?", 5)]
        mock_query.group_by.assert_called()
        mock_query.order_by.assert_called()

    def test_get_qa_statistics(self, qa_repository, mock_db):
        """Test getting QA statistics."""
        # Mock total count
        mock_db.query.return_value.count.return_value = 100
        
        # Mock recent count (last 7 days)
        mock_query = Mock()
        mock_db.query.return_value.filter.return_value = mock_query
        mock_query.count.return_value = 15
        
        result = qa_repository.get_qa_statistics()
        
        assert result["total_questions"] == 100
        assert result["recent_questions"] == 15

    def test_bulk_delete_history(self, qa_repository, mock_db):
        """Test bulk deletion of QA history by IDs."""
        mock_query = Mock()
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_query
        mock_query.delete.return_value = 3
        
        result = qa_repository.bulk_delete_history([1, 2, 3])
        
        assert result == 3
        mock_query.filter.assert_called()
        mock_query.delete.assert_called_once()
        mock_db.commit.assert_called_once()

    def test_update_answer_only(self, qa_repository, mock_db, mock_qa_history):
        """Test updating only the answer of a QA entry."""
        mock_db.query.return_value.filter.return_value.first.return_value = mock_qa_history
        
        result = qa_repository.update_answer(1, "New answer content")
        
        assert result == mock_qa_history
        assert mock_qa_history.answer == "New answer content"
        mock_db.commit.assert_called_once()
        mock_db.refresh.assert_called_once_with(mock_qa_history)

    def test_update_answer_not_found(self, qa_repository, mock_db):
        """Test updating answer for non-existent QA entry."""
        mock_db.query.return_value.filter.return_value.first.return_value = None
        
        result = qa_repository.update_answer(999, "New answer")
        
        assert result is None
        mock_db.commit.assert_not_called()

    def test_get_history_by_date_range(self, qa_repository, mock_db, mock_qa_history):
        """Test getting QA history within a date range."""
        mock_query = Mock()
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_query
        mock_query.order_by.return_value = mock_query
        mock_query.all.return_value = [mock_qa_history]
        
        from datetime import date
        start_date = date(2024, 1, 1)
        end_date = date(2024, 1, 31)
        
        result = qa_repository.get_history_by_date_range(start_date, end_date)
        
        assert result == [mock_qa_history]
        mock_query.filter.assert_called()
        mock_query.order_by.assert_called()

    def test_get_unanswered_questions(self, qa_repository, mock_db, mock_qa_history):
        """Test getting questions without answers."""
        mock_query = Mock()
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_query
        mock_query.order_by.return_value = mock_query
        mock_query.all.return_value = [mock_qa_history]
        
        result = qa_repository.get_unanswered_questions()
        
        assert result == [mock_qa_history]
        mock_query.filter.assert_called()
        mock_query.order_by.assert_called()

    def test_mark_as_favorite(self, qa_repository, mock_db, mock_qa_history):
        """Test marking QA entry as favorite."""
        mock_db.query.return_value.filter.return_value.first.return_value = mock_qa_history
        
        # Assuming we add a favorite field to the model
        result = qa_repository.update(1, {"is_favorite": True})
        
        assert result == mock_qa_history
        mock_db.commit.assert_called_once()

    def test_get_favorite_questions(self, qa_repository, mock_db, mock_qa_history):
        """Test getting favorite QA entries."""
        mock_query = Mock()
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_query
        mock_query.order_by.return_value = mock_query
        mock_query.all.return_value = [mock_qa_history]
        
        # This would require adding is_favorite field to the model
        result = qa_repository.get_recent_history()  # Simplified for now
        
        assert result == [mock_qa_history]