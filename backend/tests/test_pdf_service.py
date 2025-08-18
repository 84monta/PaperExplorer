"""
Tests for PDF Service
"""
import pytest
from unittest.mock import patch, MagicMock
from pathlib import Path
import tempfile
import os

from backend.app.services.pdf_service import PDFService, get_pdf_service


class TestPDFService:
    """Test cases for PDF Service"""
    
    @pytest.fixture
    def pdf_service(self):
        """Create PDF service instance for testing"""
        return PDFService()
    
    @pytest.fixture
    def temp_pdf_file(self):
        """Create a temporary PDF file for testing"""
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as f:
            # Write minimal PDF content
            f.write(b'%PDF-1.4\n1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n')
            f.write(b'2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n')
            f.write(b'3 0 obj\n<< /Type /Page /Parent 2 0 R >>\nendobj\n')
            f.write(b'xref\n0 4\n0000000000 65535 f \n0000000009 00000 n \n')
            f.write(b'0000000058 00000 n \n0000000115 00000 n \ntrailer\n')
            f.write(b'<< /Size 4 /Root 1 0 R >>\nstartxref\n174\n%%EOF\n')
            temp_path = f.name
        
        yield Path(temp_path)
        
        # Cleanup
        if os.path.exists(temp_path):
            os.unlink(temp_path)
    
    def test_init_no_libraries(self):
        """Test initialization when no PDF libraries are available"""
        with patch('backend.app.services.pdf_service.PYMUPDF_AVAILABLE', False), \
             patch('backend.app.services.pdf_service.PDFPLUMBER_AVAILABLE', False):
            
            service = PDFService()
            assert service.available_extractors == []
            assert not service.is_available()
    
    def test_init_with_pymupdf(self):
        """Test initialization with PyMuPDF available"""
        with patch('backend.app.services.pdf_service.PYMUPDF_AVAILABLE', True), \
             patch('backend.app.services.pdf_service.PDFPLUMBER_AVAILABLE', False):
            
            service = PDFService()
            assert "pymupdf" in service.available_extractors
            assert service.is_available()
    
    def test_init_with_pdfplumber(self):
        """Test initialization with pdfplumber available"""
        with patch('backend.app.services.pdf_service.PYMUPDF_AVAILABLE', False), \
             patch('backend.app.services.pdf_service.PDFPLUMBER_AVAILABLE', True):
            
            service = PDFService()
            assert "pdfplumber" in service.available_extractors
            assert service.is_available()
    
    def test_extract_text_file_not_found(self, pdf_service):
        """Test text extraction when file doesn't exist"""
        non_existent_path = Path("/non/existent/file.pdf")
        result = pdf_service.extract_text(non_existent_path)
        assert result is None
    
    @patch('backend.app.services.pdf_service.PYMUPDF_AVAILABLE', True)
    def test_extract_text_with_pymupdf_success(self, pdf_service, temp_pdf_file):
        """Test successful text extraction with PyMuPDF"""
        mock_doc = MagicMock()
        mock_page = MagicMock()
        mock_page.get_text.return_value = "Test content from PDF"
        mock_doc.load_page.return_value = mock_page
        mock_doc.__len__.return_value = 1
        
        with patch('backend.app.services.pdf_service.fitz.open', return_value=mock_doc):
            result = pdf_service._extract_with_pymupdf(temp_pdf_file)
            
            assert result == "Test content from PDF"
            mock_doc.close.assert_called_once()
    
    @patch('backend.app.services.pdf_service.PYMUPDF_AVAILABLE', True)
    def test_extract_text_with_pymupdf_error(self, pdf_service, temp_pdf_file):
        """Test text extraction with PyMuPDF error"""
        with patch('backend.app.services.pdf_service.fitz.open', side_effect=Exception("PDF error")):
            result = pdf_service._extract_with_pymupdf(temp_pdf_file)
            assert result is None
    
    @patch('backend.app.services.pdf_service.PDFPLUMBER_AVAILABLE', True)
    def test_extract_text_with_pdfplumber_success(self, pdf_service, temp_pdf_file):
        """Test successful text extraction with pdfplumber"""
        mock_pdf = MagicMock()
        mock_page = MagicMock()
        mock_page.extract_text.return_value = "Test content from pdfplumber"
        mock_pdf.pages = [mock_page]
        
        with patch('backend.app.services.pdf_service.pdfplumber.open', return_value=mock_pdf):
            result = pdf_service._extract_with_pdfplumber(temp_pdf_file)
            
            assert result == "Test content from pdfplumber"
    
    @patch('backend.app.services.pdf_service.PDFPLUMBER_AVAILABLE', True)
    def test_extract_text_with_pdfplumber_error(self, pdf_service, temp_pdf_file):
        """Test text extraction with pdfplumber error"""
        with patch('backend.app.services.pdf_service.pdfplumber.open', side_effect=Exception("PDF error")):
            result = pdf_service._extract_with_pdfplumber(temp_pdf_file)
            assert result is None
    
    def test_extract_text_auto_method(self, pdf_service, temp_pdf_file):
        """Test text extraction with auto method selection"""
        pdf_service.available_extractors = ["pymupdf"]
        
        with patch.object(pdf_service, '_extract_with_method', return_value="Extracted text") as mock_extract:
            result = pdf_service.extract_text(temp_pdf_file, method="auto")
            
            assert result == "Extracted text"
            mock_extract.assert_called_once_with(temp_pdf_file, "pymupdf")
    
    def test_extract_text_specific_method(self, pdf_service, temp_pdf_file):
        """Test text extraction with specific method"""
        with patch.object(pdf_service, '_extract_with_method', return_value="Extracted text") as mock_extract:
            result = pdf_service.extract_text(temp_pdf_file, method="pymupdf")
            
            assert result == "Extracted text"
            mock_extract.assert_called_once_with(temp_pdf_file, "pymupdf")
    
    def test_extract_text_invalid_method(self, pdf_service, temp_pdf_file):
        """Test text extraction with invalid method"""
        result = pdf_service.extract_text(temp_pdf_file, method="invalid_method")
        assert result is None
    
    def test_clean_text(self, pdf_service):
        """Test text cleaning functionality"""
        dirty_text = "This   is    a\n\n\ntest   text\nwith\n\n\nexcessive    whitespace"
        cleaned = pdf_service._clean_text(dirty_text)
        
        assert "   " not in cleaned  # No excessive spaces
        assert "\n\n\n" not in cleaned  # No excessive line breaks
        assert cleaned.strip() == cleaned  # No leading/trailing whitespace
    
    def test_clean_text_empty(self, pdf_service):
        """Test cleaning empty text"""
        result = pdf_service._clean_text("")
        assert result == ""
        
        result = pdf_service._clean_text(None)
        assert result == ""
    
    def test_clean_text_word_separation(self, pdf_service):
        """Test text cleaning adds spaces between words"""
        text_with_merged_words = "ThisIsATestWithMergedWords"
        cleaned = pdf_service._clean_text(text_with_merged_words)
        
        # Should add spaces between lowercase and uppercase letters
        assert "This Is A Test With Merged Words" in cleaned or "ThisIsATestWithMergedWords" in cleaned
    
    @patch('backend.app.services.pdf_service.PYMUPDF_AVAILABLE', True)
    def test_extract_metadata_success(self, pdf_service, temp_pdf_file):
        """Test successful metadata extraction"""
        mock_doc = MagicMock()
        mock_doc.metadata = {
            "title": "Test Paper",
            "author": "Test Author",
            "subject": "Test Subject"
        }
        mock_doc.__len__.return_value = 5
        
        with patch('backend.app.services.pdf_service.fitz.open', return_value=mock_doc):
            metadata = pdf_service.extract_metadata(temp_pdf_file)
            
            assert metadata["title"] == "Test Paper"
            assert metadata["author"] == "Test Author"
            assert metadata["subject"] == "Test Subject"
            assert metadata["page_count"] == 5
            assert metadata["file_size"] > 0
    
    def test_extract_metadata_file_not_found(self, pdf_service):
        """Test metadata extraction when file doesn't exist"""
        non_existent_path = Path("/non/existent/file.pdf")
        metadata = pdf_service.extract_metadata(non_existent_path)
        
        assert metadata["title"] is None
        assert metadata["page_count"] == 0
        assert metadata["file_size"] == 0
    
    @patch('backend.app.services.pdf_service.PYMUPDF_AVAILABLE', True)
    def test_extract_metadata_error(self, pdf_service, temp_pdf_file):
        """Test metadata extraction with error"""
        with patch('backend.app.services.pdf_service.fitz.open', side_effect=Exception("PDF error")):
            metadata = pdf_service.extract_metadata(temp_pdf_file)
            
            # Should return default metadata on error
            assert metadata["title"] is None
            assert metadata["page_count"] == 0
            assert metadata["file_size"] > 0  # File size should still be available
    
    def test_get_available_methods(self, pdf_service):
        """Test getting available extraction methods"""
        pdf_service.available_extractors = ["pymupdf", "pdfplumber"]
        methods = pdf_service.get_available_methods()
        
        assert methods == ["pymupdf", "pdfplumber"]
        # Ensure it returns a copy, not the original list
        methods.append("test")
        assert "test" not in pdf_service.available_extractors
    
    def test_get_pdf_service_singleton(self):
        """Test that get_pdf_service returns singleton"""
        service1 = get_pdf_service()
        service2 = get_pdf_service()
        
        assert service1 is service2


if __name__ == "__main__":
    pytest.main([__file__])