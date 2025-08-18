"""
Translation service for academic paper abstracts.
Provides Google Translate API and LM Studio integration with caching functionality.
"""

import logging
from typing import Optional, Dict, Any
from deep_translator import GoogleTranslator
import hashlib
import json
from pathlib import Path
import asyncio
from functools import lru_cache
import aiohttp
import time

logger = logging.getLogger(__name__)


class TranslationService:
    """Service for translating academic paper abstracts to Japanese."""
    
    def __init__(self, cache_dir: str = "data/translation_cache", provider: str = "google", 
                 lm_studio_config: Optional[Dict[str, Any]] = None):
        """
        Initialize translation service with caching.
        
        Args:
            cache_dir: Directory to store translation cache files
            provider: Translation provider ('google', 'lm_studio', etc.)
            lm_studio_config: Configuration for LM Studio if using that provider
        """
        self.provider = provider
        self.lm_studio_config = lm_studio_config or {}
        
        # Initialize Google Translator for fallback
        self.translator = GoogleTranslator(source='en', target='ja')
        
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self._cache_file = self.cache_dir / "translations.json"
        self._cache = self._load_cache()
    
    def _load_cache(self) -> Dict[str, str]:
        """Load translation cache from file."""
        try:
            if self._cache_file.exists():
                with open(self._cache_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            logger.warning(f"Failed to load translation cache: {e}")
        return {}
    
    def _save_cache(self) -> None:
        """Save translation cache to file."""
        try:
            with open(self._cache_file, 'w', encoding='utf-8') as f:
                json.dump(self._cache, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"Failed to save translation cache: {e}")
    
    def _get_cache_key(self, text: str) -> str:
        """Generate cache key for given text."""
        return hashlib.md5(text.encode('utf-8')).hexdigest()
    
    async def translate_to_japanese(self, text: str) -> Optional[str]:
        """
        Translate English text to Japanese.
        
        Args:
            text: English text to translate
            
        Returns:
            Japanese translation or None if translation fails
        """
        if not text or not text.strip():
            return None
        
        # Check cache first
        cache_key = self._get_cache_key(f"{self.provider}:{text}")
        if cache_key in self._cache:
            logger.debug(f"Translation cache hit for key: {cache_key}")
            return self._cache[cache_key]
        
        try:
            # Choose translation method based on provider
            if self.provider == "lm_studio":
                result = await self._translate_with_lm_studio(text)
            else:
                # Default to Google Translate
                loop = asyncio.get_event_loop()
                result = await loop.run_in_executor(
                    None, 
                    self._translate_sync, 
                    text
                )
            
            if result:
                # Cache the result
                self._cache[cache_key] = result
                self._save_cache()
                logger.info(f"Successfully translated and cached text with {self.provider} (length: {len(text)})")
            
            return result
            
        except Exception as e:
            logger.error(f"Translation failed with {self.provider}: {e}")
            return None
    
    def _translate_sync(self, text: str) -> Optional[str]:
        """
        Synchronous translation method using Google Translate.
        
        Args:
            text: Text to translate
            
        Returns:
            Translated text or None if translation fails
        """
        try:
            result = self.translator.translate(text)
            return result if result else None
        except Exception as e:
            logger.error(f"Google Translate API error: {e}")
            return None
    
    async def _translate_with_lm_studio(self, text: str) -> Optional[str]:
        """
        Translate text using LM Studio.
        
        Args:
            text: Text to translate
            
        Returns:
            Translated text or None if translation fails
        """
        base_url = self.lm_studio_config.get('base_url', 'http://localhost:1234')
        model = self.lm_studio_config.get('model', '')
        timeout = self.lm_studio_config.get('timeout', 60)
        
        if not model:
            logger.error("LM Studio model not configured for translation")
            return None
        
        # Create translation prompt
        prompt = f"""Please translate the following English text to Japanese. Only provide the Japanese translation, no explanations or additional text.

English text:
{text}

Japanese translation:"""
        
        try:
            headers = {"Content-Type": "application/json"}
            api_key = self.lm_studio_config.get('api_key')
            if api_key:
                headers["Authorization"] = f"Bearer {api_key}"
            
            payload = {
                "model": model,
                "messages": [
                    {"role": "user", "content": prompt}
                ],
                "max_tokens": 2000,
                "temperature": 0.1,  # Low temperature for consistent translation
                "stream": False
            }
            
            timeout_config = aiohttp.ClientTimeout(total=timeout)
            
            async with aiohttp.ClientSession(timeout=timeout_config) as session:
                async with session.post(
                    f"{base_url}/v1/chat/completions",
                    json=payload,
                    headers=headers
                ) as response:
                    
                    if response.status == 200:
                        data = await response.json()
                        
                        if 'choices' in data and len(data['choices']) > 0:
                            translation = data['choices'][0]['message']['content'].strip()
                            
                            # Clean up the translation (remove any extra formatting)
                            translation = self._clean_lm_studio_translation(translation)
                            
                            logger.info(f"LM Studio translation successful")
                            return translation
                        else:
                            logger.error("No translation choices returned from LM Studio")
                            return None
                    else:
                        error_text = await response.text()
                        logger.error(f"LM Studio translation failed: {response.status} - {error_text}")
                        return None
        
        except asyncio.TimeoutError:
            logger.error("LM Studio translation timeout")
            return None
        except aiohttp.ClientConnectorError:
            logger.error("Cannot connect to LM Studio for translation")
            return None
        except Exception as e:
            logger.error(f"LM Studio translation error: {e}")
            return None
    
    def _clean_lm_studio_translation(self, translation: str) -> str:
        """
        Clean up LM Studio translation output.
        
        Args:
            translation: Raw translation from LM Studio
            
        Returns:
            Cleaned translation
        """
        # Remove common prefixes that LM Studio might add
        prefixes_to_remove = [
            "Japanese translation:",
            "Translation:",
            "日本語訳:",
            "翻訳:",
        ]
        
        for prefix in prefixes_to_remove:
            if translation.lower().startswith(prefix.lower()):
                translation = translation[len(prefix):].strip()
        
        # Remove quotes if the entire translation is wrapped in them
        if (translation.startswith('"') and translation.endswith('"')) or \
           (translation.startswith("'") and translation.endswith("'")):
            translation = translation[1:-1]
        
        return translation.strip()
    
    async def translate_abstract(self, abstract: str) -> Optional[str]:
        """
        Translate academic paper abstract to Japanese.
        
        Args:
            abstract: English abstract text
            
        Returns:
            Japanese translation or None if translation fails
        """
        if not abstract:
            return None
        
        # Clean and prepare text for translation
        cleaned_abstract = self._clean_abstract_text(abstract)
        
        return await self.translate_to_japanese(cleaned_abstract)
    
    def _clean_abstract_text(self, text: str) -> str:
        """
        Clean abstract text for better translation quality.
        
        Args:
            text: Raw abstract text
            
        Returns:
            Cleaned text
        """
        # Remove excessive whitespace
        text = ' '.join(text.split())
        
        # Remove common LaTeX commands that might interfere with translation
        text = text.replace('\\', '')
        text = text.replace('$', '')
        
        return text.strip()
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """
        Get translation cache statistics.
        
        Returns:
            Dictionary with cache statistics
        """
        return {
            "cache_size": len(self._cache),
            "cache_file_exists": self._cache_file.exists(),
            "cache_file_path": str(self._cache_file)
        }
    
    def clear_cache(self) -> bool:
        """
        Clear translation cache.
        
        Returns:
            True if cache was cleared successfully
        """
        try:
            self._cache.clear()
            if self._cache_file.exists():
                self._cache_file.unlink()
            logger.info("Translation cache cleared")
            return True
        except Exception as e:
            logger.error(f"Failed to clear translation cache: {e}")
            return False


# Global translation service instance
_translation_service: Optional[TranslationService] = None


def get_translation_service(provider: str = "google", 
                          lm_studio_config: Optional[Dict[str, Any]] = None) -> TranslationService:
    """Get global translation service instance."""
    global _translation_service
    if _translation_service is None or _translation_service.provider != provider:
        _translation_service = TranslationService(
            provider=provider,
            lm_studio_config=lm_studio_config
        )
    return _translation_service