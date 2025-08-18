"""
PDF Service for extracting text content from academic papers.
Supports PyMuPDF and pdfplumber for robust text extraction.
"""
import logging
from pathlib import Path
from typing import Optional, Dict, Any
import re

try:
    import fitz  # PyMuPDF
    PYMUPDF_AVAILABLE = True
except ImportError:
    PYMUPDF_AVAILABLE = False

try:
    import pdfplumber
    PDFPLUMBER_AVAILABLE = True
except ImportError:
    PDFPLUMBER_AVAILABLE = False

logger = logging.getLogger(__name__)


class PDFService:
    """Service for extracting text content from PDF files."""
    
    def __init__(self):
        self.available_extractors = []
        if PYMUPDF_AVAILABLE:
            self.available_extractors.append("pymupdf")
        if PDFPLUMBER_AVAILABLE:
            self.available_extractors.append("pdfplumber")
        
        if not self.available_extractors:
            logger.warning("No PDF extraction libraries available. Please install PyMuPDF or pdfplumber.")
    
    def extract_text(self, pdf_path: Path, method: str = "auto") -> Optional[str]:
        """
        Extract text content from PDF file.
        
        Args:
            pdf_path: Path to the PDF file
            method: Extraction method ("auto", "pymupdf", "pdfplumber")
            
        Returns:
            Extracted text content or None if failed
        """
        if not pdf_path.exists():
            logger.error(f"PDF file not found: {pdf_path}")
            return None
        
        if method == "auto":
            # Try PyMuPDF first, then pdfplumber
            for extractor in self.available_extractors:
                try:
                    text = self._extract_with_method(pdf_path, extractor)
                    if text and len(text.strip()) > 100:  # Ensure we got meaningful content
                        return self._clean_text(text)
                except Exception as e:
                    logger.warning(f"Failed to extract with {extractor}: {str(e)}")
                    continue
            return None
        else:
            try:
                text = self._extract_with_method(pdf_path, method)
                return self._clean_text(text) if text else None
            except Exception as e:
                logger.error(f"Failed to extract text with {method}: {str(e)}")
                return None
    
    def _extract_with_method(self, pdf_path: Path, method: str) -> Optional[str]:
        """Extract text using specific method."""
        if method == "pymupdf" and PYMUPDF_AVAILABLE:
            return self._extract_with_pymupdf(pdf_path)
        elif method == "pdfplumber" and PDFPLUMBER_AVAILABLE:
            return self._extract_with_pdfplumber(pdf_path)
        else:
            raise ValueError(f"Extraction method '{method}' not available")
    
    def _extract_with_pymupdf(self, pdf_path: Path) -> Optional[str]:
        """Extract text using PyMuPDF."""
        try:
            doc = fitz.open(str(pdf_path))
            text_parts = []
            
            for page_num in range(len(doc)):
                page = doc.load_page(page_num)
                text = page.get_text()
                if text.strip():
                    text_parts.append(text)
            
            doc.close()
            return "\n\n".join(text_parts) if text_parts else None
            
        except Exception as e:
            logger.error(f"PyMuPDF extraction failed: {str(e)}")
            return None
    
    def _extract_with_pdfplumber(self, pdf_path: Path) -> Optional[str]:
        """Extract text using pdfplumber."""
        try:
            text_parts = []
            
            with pdfplumber.open(str(pdf_path)) as pdf:
                for page in pdf.pages:
                    text = page.extract_text()
                    if text and text.strip():
                        text_parts.append(text)
            
            return "\n\n".join(text_parts) if text_parts else None
            
        except Exception as e:
            logger.error(f"pdfplumber extraction failed: {str(e)}")
            return None
    
    def _clean_text(self, text: str) -> str:
        """
        Clean and normalize extracted text.
        
        Args:
            text: Raw extracted text
            
        Returns:
            Cleaned text
        """
        if not text:
            return ""
        
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove page numbers and headers/footers (common patterns)
        text = re.sub(r'\n\s*\d+\s*\n', '\n', text)  # Standalone page numbers
        text = re.sub(r'\n\s*Page \d+.*?\n', '\n', text, flags=re.IGNORECASE)
        
        # Fix common PDF extraction issues
        text = re.sub(r'([a-z])([A-Z])', r'\1 \2', text)  # Add space between words
        text = re.sub(r'([.!?])([A-Z])', r'\1 \2', text)  # Add space after sentences
        
        # Remove excessive line breaks
        text = re.sub(r'\n{3,}', '\n\n', text)
        
        # Remove leading/trailing whitespace
        text = text.strip()
        
        return text
    
    def extract_metadata(self, pdf_path: Path) -> Dict[str, Any]:
        """
        Extract metadata from PDF file.
        
        Args:
            pdf_path: Path to the PDF file
            
        Returns:
            Dictionary with metadata information
        """
        metadata = {
            "title": None,
            "author": None,
            "subject": None,
            "creator": None,
            "producer": None,
            "creation_date": None,
            "modification_date": None,
            "page_count": 0,
            "file_size": 0
        }
        
        if not pdf_path.exists():
            return metadata
        
        try:
            metadata["file_size"] = pdf_path.stat().st_size
            
            if PYMUPDF_AVAILABLE:
                doc = fitz.open(str(pdf_path))
                pdf_metadata = doc.metadata
                metadata.update({
                    "title": pdf_metadata.get("title"),
                    "author": pdf_metadata.get("author"),
                    "subject": pdf_metadata.get("subject"),
                    "creator": pdf_metadata.get("creator"),
                    "producer": pdf_metadata.get("producer"),
                    "creation_date": pdf_metadata.get("creationDate"),
                    "modification_date": pdf_metadata.get("modDate"),
                    "page_count": len(doc)
                })
                doc.close()
            elif PDFPLUMBER_AVAILABLE:
                with pdfplumber.open(str(pdf_path)) as pdf:
                    metadata["page_count"] = len(pdf.pages)
                    if hasattr(pdf, 'metadata') and pdf.metadata:
                        pdf_metadata = pdf.metadata
                        metadata.update({
                            "title": pdf_metadata.get("/Title"),
                            "author": pdf_metadata.get("/Author"),
                            "subject": pdf_metadata.get("/Subject"),
                            "creator": pdf_metadata.get("/Creator"),
                            "producer": pdf_metadata.get("/Producer"),
                            "creation_date": pdf_metadata.get("/CreationDate"),
                            "modification_date": pdf_metadata.get("/ModDate")
                        })
        
        except Exception as e:
            logger.error(f"Failed to extract PDF metadata: {str(e)}")
        
        return metadata
    
    def is_available(self) -> bool:
        """Check if PDF extraction is available."""
        return len(self.available_extractors) > 0
    
    def get_available_methods(self) -> list[str]:
        """Get list of available extraction methods."""
        return self.available_extractors.copy()


# Global PDF service instance
_pdf_service: Optional[PDFService] = None


def get_pdf_service() -> PDFService:
    """Get or create PDF service instance."""
    global _pdf_service
    if _pdf_service is None:
        _pdf_service = PDFService()
    return _pdf_service