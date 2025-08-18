"""
Tests for translation service.
"""

import pytest
import asyncio
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch, AsyncMock

from backend.app.services.translation_service import TranslationService, get_translation_service


class TestTranslationService:
    """Test cases for TranslationService."""
    
    @pytest.fixture
    def temp_cache_dir(self):
        """Create temporary cache directory for testing."""
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def translation_service(self, temp_cache_dir):
        """Create translation service with temporary cache directory."""
        return TranslationService(cache_dir=temp_cache_dir)
    
    def test_init(self, temp_cache_dir):
        """Test translation service initialization."""
        service = TranslationService(cache_dir=temp_cache_dir)
        
        assert service.cache_dir == Path(temp_cache_dir)
        assert service.cache_dir.exists()
        assert service._cache_file == Path(temp_cache_dir) / "translations.json"
        assert isinstance(service._cache, dict)
    
    def test_get_cache_key(self, translation_service):
        """Test cache key generation."""
        text1 = "Hello world"
        text2 = "Hello world"
        text3 = "Different text"
        
        key1 = translation_service._get_cache_key(text1)
        key2 = translation_service._get_cache_key(text2)
        key3 = translation_service._get_cache_key(text3)
        
        assert key1 == key2  # Same text should produce same key
        assert key1 != key3  # Different text should produce different key
        assert len(key1) == 32  # MD5 hash length
    
    def test_clean_abstract_text(self, translation_service):
        """Test abstract text cleaning."""
        # Test whitespace normalization
        text1 = "This  is   a    test"
        cleaned1 = translation_service._clean_abstract_text(text1)
        assert cleaned1 == "This is a test"
        
        # Test LaTeX command removal
        text2 = "This is a $formula$ with \\command"
        cleaned2 = translation_service._clean_abstract_text(text2)
        assert cleaned2 == "This is a formula with command"
        
        # Test strip
        text3 = "  Text with spaces  "
        cleaned3 = translation_service._clean_abstract_text(text3)
        assert cleaned3 == "Text with spaces"
    
    @pytest.mark.asyncio
    async def test_translate_to_japanese_with_cache(self, translation_service):
        """Test translation with caching."""
        text = "Hello world"
        expected_translation = "こんにちは世界"
        
        with patch.object(translation_service.translator, 'translate', return_value=expected_translation):
            # First call should hit the translator
            result1 = await translation_service.translate_to_japanese(text)
            assert result1 == expected_translation
            
            # Second call should hit the cache
            result2 = await translation_service.translate_to_japanese(text)
            assert result2 == expected_translation
            
            # Translator should only be called once
            translation_service.translator.translate.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_translate_to_japanese_empty_text(self, translation_service):
        """Test translation with empty text."""
        result1 = await translation_service.translate_to_japanese("")
        result2 = await translation_service.translate_to_japanese("   ")
        result3 = await translation_service.translate_to_japanese(None)
        
        assert result1 is None
        assert result2 is None
        assert result3 is None
    
    @pytest.mark.asyncio
    async def test_translate_to_japanese_error_handling(self, translation_service):
        """Test translation error handling."""
        text = "Hello world"
        
        with patch.object(translation_service.translator, 'translate', side_effect=Exception("API Error")):
            result = await translation_service.translate_to_japanese(text)
            assert result is None
    
    @pytest.mark.asyncio
    async def test_translate_abstract(self, translation_service):
        """Test abstract translation."""
        abstract = "This is a  scientific  abstract with $math$ and \\LaTeX"
        expected_translation = "これは科学的な要約です"
        
        with patch.object(translation_service.translator, 'translate', return_value=expected_translation):
            result = await translation_service.translate_abstract(abstract)
            assert result == expected_translation
            
            # Check that text was cleaned before translation
            call_args = translation_service.translator.translate.call_args[0]
            assert call_args[0] == "This is a scientific abstract with math and LaTeX"
    
    @pytest.mark.asyncio
    async def test_translate_abstract_empty(self, translation_service):
        """Test abstract translation with empty input."""
        result = await translation_service.translate_abstract("")
        assert result is None
        
        result = await translation_service.translate_abstract(None)
        assert result is None
    
    def test_cache_persistence(self, temp_cache_dir):
        """Test cache persistence across service instances."""
        text = "Hello world"
        translation = "こんにちは世界"
        
        # Create first service instance and add to cache
        service1 = TranslationService(cache_dir=temp_cache_dir)
        cache_key = service1._get_cache_key(text)
        service1._cache[cache_key] = translation
        service1._save_cache()
        
        # Create second service instance and check cache
        service2 = TranslationService(cache_dir=temp_cache_dir)
        assert cache_key in service2._cache
        assert service2._cache[cache_key] == translation
    
    def test_get_cache_stats(self, translation_service):
        """Test cache statistics."""
        # Add some items to cache
        translation_service._cache["key1"] = "value1"
        translation_service._cache["key2"] = "value2"
        
        stats = translation_service.get_cache_stats()
        
        assert stats["cache_size"] == 2
        assert "cache_file_exists" in stats
        assert "cache_file_path" in stats
        assert isinstance(stats["cache_file_path"], str)
    
    def test_clear_cache(self, translation_service):
        """Test cache clearing."""
        # Add items to cache
        translation_service._cache["key1"] = "value1"
        translation_service._cache["key2"] = "value2"
        translation_service._save_cache()
        
        # Clear cache
        result = translation_service.clear_cache()
        
        assert result is True
        assert len(translation_service._cache) == 0
        assert not translation_service._cache_file.exists()
    
    def test_get_translation_service_singleton(self):
        """Test global translation service singleton."""
        service1 = get_translation_service()
        service2 = get_translation_service()
        
        assert service1 is service2  # Should be the same instance


class TestTranslationServiceIntegration:
    """Integration tests for translation service."""
    
    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_real_translation(self):
        """Test real translation (requires internet connection)."""
        service = TranslationService()
        
        # Test with a simple English text
        text = "This is a test"
        result = await service.translate_to_japanese(text)
        
        # Should return some Japanese text
        assert result is not None
        assert len(result) > 0
        # Basic check that it's likely Japanese (contains hiragana/katakana/kanji)
        assert any(ord(char) > 127 for char in result)
    
    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_real_abstract_translation(self):
        """Test real abstract translation (requires internet connection)."""
        service = TranslationService()
        
        abstract = """
        Machine learning has revolutionized many fields of science and technology.
        This paper presents a novel approach to deep learning that improves
        accuracy while reducing computational complexity.
        """
        
        result = await service.translate_abstract(abstract)
        
        assert result is not None
        assert len(result) > 0
        # Should be shorter than original due to Japanese text density
        assert len(result) < len(abstract) * 2