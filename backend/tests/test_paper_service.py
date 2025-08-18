"""
Tests for paper service functionality
"""

import pytest
import asyncio
import tempfile
import os
from unittest.mock import Mock, patch, AsyncMock
from sqlalchemy.orm import Session

from backend.app.services.paper_service import PaperService
from backend.app.models.paper import Paper
from backend.app.schemas.paper import PaperDownloadResponse


class TestPaperService:
    """Test cases for PaperService"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.mock_db = Mock(spec=Session)
        self.temp_dir = tempfile.mkdtemp()
        
        # Mock settings service to avoid database dependency
        with patch('backend.app.services.paper_service.SettingsService') as mock_settings_service:
            mock_settings_service.return_value.get_app_config.return_value = Mock(
                translation=Mock(provider="google", api_key="test_key"),
                llm=Mock(provider="lm_studio", base_url="http://localhost:1234", model="test_model", timeout=60)
            )
            self.paper_service = PaperService(self.mock_db, self.temp_dir)
    
    def teardown_method(self):
        """Clean up test fixtures"""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_generate_filename(self):
        """Test filename generation"""
        # Test with ArXiv paper
        paper = Paper(
            id=1,
            title="Test Paper Title",
            arxiv_id="2301.12345",
            authors="Test Author"
        )
        
        filename = self.paper_service._generate_filename(paper)
        assert filename == "arxiv_2301.12345_Test_Paper_Title.pdf"
        
        # Test with PubMed paper
        paper.arxiv_id = None
        paper.pubmed_id = "12345678"
        
        filename = self.paper_service._generate_filename(paper)
        assert filename == "pubmed_12345678_Test_Paper_Title.pdf"
    
    def test_get_pdf_url(self):
        """Test PDF URL generation"""
        # Test ArXiv URL
        paper = Paper(
            id=1,
            title="Test Paper",
            arxiv_id="2301.12345",
            authors="Test Author"
        )
        
        url = self.paper_service._get_pdf_url(paper)
        assert url == "https://arxiv.org/pdf/2301.12345.pdf"
        
        # Test PubMed (should return None)
        paper.arxiv_id = None
        paper.pubmed_id = "12345678"
        
        url = self.paper_service._get_pdf_url(paper)
        assert url is None
    
    @pytest.mark.asyncio
    async def test_download_paper_pdf_success(self):
        """Test successful PDF download"""
        # Mock paper
        paper = Paper(
            id=1,
            title="Test Paper",
            arxiv_id="2301.12345",
            authors="Test Author",
            abstract="Test abstract",
            published_date="2023-01-01"
        )
        
        # Mock HTTP response
        mock_response = Mock()
        mock_response.content = b"%PDF-1.4 fake pdf content"
        mock_response.headers = {"content-type": "application/pdf"}
        mock_response.raise_for_status = Mock()
        
        # Mock paper repository
        mock_paper_repo = Mock()
        mock_paper_repo.update_download_status.return_value = paper
        self.paper_service.paper_repo = mock_paper_repo
        
        with patch('httpx.AsyncClient') as mock_client:
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(return_value=mock_response)
            
            result = await self.paper_service.download_paper_pdf(paper)
            
            assert result["status"] == "success"
            assert result["paper_id"] == 1
            assert "path" in result
    
    @pytest.mark.asyncio
    async def test_download_paper_pdf_already_downloaded(self):
        """Test download when PDF already exists"""
        # Create a temporary file
        temp_file = os.path.join(self.temp_dir, "test.pdf")
        with open(temp_file, "w") as f:
            f.write("test")
        
        paper = Paper(
            id=1,
            title="Test Paper",
            arxiv_id="2301.12345",
            authors="Test Author",
            pdf_path=temp_file
        )
        
        result = await self.paper_service.download_paper_pdf(paper)
        
        assert result["status"] == "already_downloaded"
        assert result["paper_id"] == 1
    
    @pytest.mark.asyncio
    async def test_download_papers_batch(self):
        """Test batch download functionality"""
        # Mock papers
        papers = [
            Paper(id=1, title="Paper 1", arxiv_id="2301.12345", authors="Author 1"),
            Paper(id=2, title="Paper 2", arxiv_id="2301.12346", authors="Author 2")
        ]
        
        # Mock paper repository
        mock_paper_repo = Mock()
        mock_paper_repo.get.side_effect = lambda paper_id: papers[paper_id - 1] if paper_id <= len(papers) else None
        self.paper_service.paper_repo = mock_paper_repo
        
        # Mock download results
        with patch.object(self.paper_service, 'download_paper_pdf') as mock_download:
            mock_download.side_effect = [
                {"paper_id": 1, "status": "success", "message": "Downloaded"},
                {"paper_id": 2, "status": "error", "message": "Failed"}
            ]
            
            result = await self.paper_service.download_papers_batch([1, 2])
            
            assert isinstance(result, PaperDownloadResponse)
            assert result.total_requested == 2
            assert result.total_successful == 1
            assert result.total_failed == 1
            assert 1 in result.successful_downloads
    
    def test_get_download_stats(self):
        """Test download statistics"""
        # Mock database queries
        self.mock_db.query.return_value.count.side_effect = [10, 5]  # total, downloaded
        
        mock_paper_repo = Mock()
        mock_paper_repo.get_downloaded_papers.return_value = []
        self.paper_service.paper_repo = mock_paper_repo
        
        stats = self.paper_service.get_download_stats()
        
        assert stats["total_papers"] == 10
        assert stats["downloaded_papers"] == 5
        assert stats["download_percentage"] == 50.0
        assert stats["total_file_size_bytes"] == 0
    
    def test_delete_paper_file(self):
        """Test paper file deletion"""
        # Create a temporary file
        temp_file = os.path.join(self.temp_dir, "test.pdf")
        with open(temp_file, "w") as f:
            f.write("test")
        
        paper = Paper(
            id=1,
            title="Test Paper",
            pdf_path=temp_file
        )
        
        # Mock paper repository
        mock_paper_repo = Mock()
        mock_paper_repo.get.return_value = paper
        self.paper_service.paper_repo = mock_paper_repo
        
        result = self.paper_service.delete_paper_file(1)
        
        assert result is True
        assert not os.path.exists(temp_file)
        assert paper.pdf_path is None
        assert paper.downloaded_at is None

    @pytest.mark.asyncio
    async def test_translate_paper_abstract(self):
        """Test paper abstract translation"""
        # Mock paper
        paper = Paper(
            id=1,
            title="Test Paper",
            abstract="This is a test abstract",
            abstract_ja=None
        )
        
        # Mock paper repository
        mock_paper_repo = Mock()
        mock_paper_repo.get.return_value = paper
        
        # Mock the update method to simulate setting the translation
        def mock_update_translation(paper_id, translation):
            paper.abstract_ja = translation
            return paper
        
        mock_paper_repo.update_abstract_translation = mock_update_translation
        self.paper_service.paper_repo = mock_paper_repo
        
        # Mock translation service
        mock_translation_service = AsyncMock()
        mock_translation_service.translate_abstract.return_value = "これはテストの要約です"
        self.paper_service.translation_service = mock_translation_service
        
        result = await self.paper_service.translate_paper_abstract(1)
        
        assert result["message"] == "翻訳が完了しました"
        assert result["translation"] == "これはテストの要約です"
        assert paper.abstract_ja == "これはテストの要約です"
        mock_translation_service.translate_abstract.assert_called_once_with("This is a test abstract")

    @pytest.mark.asyncio
    async def test_translate_paper_abstract_already_translated(self):
        """Test translation when abstract is already translated"""
        # Mock paper with existing translation
        paper = Paper(
            id=1,
            title="Test Paper",
            abstract="This is a test abstract",
            abstract_ja="既存の翻訳"
        )
        
        # Mock paper repository
        mock_paper_repo = Mock()
        mock_paper_repo.get.return_value = paper
        self.paper_service.paper_repo = mock_paper_repo
        
        result = await self.paper_service.translate_paper_abstract(1)
        
        assert result["message"] == "既に翻訳済みです"
        assert result["translation"] == "既存の翻訳"

    @pytest.mark.asyncio
    async def test_translate_papers_batch(self):
        """Test batch translation functionality"""
        # Mock papers
        papers = [
            Paper(id=1, title="Paper 1", abstract="Abstract 1", abstract_ja=None),
            Paper(id=2, title="Paper 2", abstract="Abstract 2", abstract_ja=None)
        ]
        
        # Mock paper repository
        mock_paper_repo = Mock()
        mock_paper_repo.get.side_effect = lambda paper_id: papers[paper_id - 1] if paper_id <= len(papers) else None
        self.paper_service.paper_repo = mock_paper_repo
        
        # Mock translation results
        with patch.object(self.paper_service, 'translate_paper_abstract') as mock_translate:
            mock_translate.side_effect = [
                {"paper_id": 1, "status": "success", "message": "翻訳が完了しました", "translation": "翻訳1"},
                {"paper_id": 2, "status": "error", "message": "翻訳に失敗しました", "error": "API Error"}
            ]
            
            result = await self.paper_service.translate_papers_batch([1, 2])
            
            assert result["total_requested"] == 2
            assert result["total_successful"] == 1
            assert result["total_failed"] == 1
            assert 1 in result["successful_translations"]


if __name__ == "__main__":
    pytest.main([__file__])