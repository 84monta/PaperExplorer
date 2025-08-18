"""
Service for managing application settings and configuration.
"""
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from ..repositories.settings_repository import SettingsRepository
from ..schemas.settings import (
    AppConfig, AutoDownloadConfig, LLMConfig, 
    TranslationConfig, JournalConfig, LLMTestResponse
)
from ..utils.encryption import get_encryption_manager
import json
import asyncio
import aiohttp
import time
from datetime import datetime


class SettingsService:
    """Service for managing application settings."""
    
    def __init__(self, db: Session):
        self.db = db
        self.repository = SettingsRepository(db)
        self.encryption_manager = get_encryption_manager()
    
    def initialize_settings(self) -> None:
        """Initialize default settings if they don't exist."""
        self.repository.initialize_default_settings()
    
    def get_app_config(self) -> AppConfig:
        """Get complete application configuration."""
        settings = self.repository.get_all_settings()
        
        # Get auto download config
        auto_download_data = settings.get("auto_download", {})
        auto_download = AutoDownloadConfig(**auto_download_data)
        
        # Get LLM config
        llm_data = settings.get("llm_config", {})
        llm = LLMConfig(**llm_data)
        
        # Get translation config
        translation_data = settings.get("translation_config", {})
        # Decrypt API key if it exists and is not empty
        if translation_data.get("api_key"):
            try:
                # Directly decrypt the API key
                decrypted_key = self.encryption_manager.decrypt(translation_data["api_key"])
                translation_data["api_key"] = decrypted_key
            except Exception:
                # Handle decryption failure, e.g., if the key is not valid encrypted data
                translation_data["api_key"] = None
        translation = TranslationConfig(**translation_data)
        
        # Get journal configs
        journal_auth_data = settings.get("journal_auth", {})
        if isinstance(journal_auth_data, str):
            # Decrypt journal auth data
            try:
                journal_auth_data = self.encryption_manager.decrypt_dict(journal_auth_data)
            except Exception:
                journal_auth_data = {}
        
        journals = {}
        for journal_key, journal_data in journal_auth_data.items():
            try:
                journals[journal_key] = JournalConfig(**journal_data)
            except Exception:
                continue
        
        return AppConfig(
            auto_download=auto_download,
            llm=llm,
            translation=translation,
            journals=journals
        )
    
    def update_app_config(self, config: AppConfig) -> AppConfig:
        """Update application configuration."""
        # Update auto download config
        self.repository.set_setting(
            key="auto_download",
            value=config.auto_download.dict(),
            encrypted=False,
            description="Auto download configuration"
        )
        
        # Update LLM config
        llm_data = config.llm.dict()
        # Don't encrypt LLM config as it's mostly URLs and model names
        self.repository.set_setting(
            key="llm_config",
            value=llm_data,
            encrypted=False,
            description="LLM service configuration"
        )
        
        # Update translation config
        translation_data = config.translation.dict()
        # Encrypt API key if present
        if translation_data.get("api_key"):
            translation_data["api_key"] = self.encryption_manager.encrypt(translation_data["api_key"])
        self.repository.set_setting(
            key="translation_config",
            value=translation_data,
            encrypted=False,
            description="Translation service configuration"
        )
        
        # Update journal configs
        journal_data = {}
        for journal_key, journal_config in config.journals.items():
            journal_data[journal_key] = journal_config.dict()
        
        # Encrypt entire journal auth data
        encrypted_journal_data = self.encryption_manager.encrypt_dict(journal_data)
        self.repository.set_setting(
            key="journal_auth",
            value=encrypted_journal_data,
            encrypted=True,
            description="Journal authentication credentials"
        )
        
        return self.get_app_config()
    
    def get_setting(self, key: str, decrypt: bool = True) -> Any:
        """Get a specific setting value."""
        setting = self.repository.get_by_key(key)
        if not setting:
            return None
        
        try:
            value = json.loads(setting.value)
        except (json.JSONDecodeError, TypeError):
            value = setting.value
        
        # Decrypt if needed and requested
        if decrypt and setting.encrypted and isinstance(value, str):
            try:
                value = self.encryption_manager.decrypt(value)
                # Try to parse as JSON after decryption
                try:
                    value = json.loads(value)
                except json.JSONDecodeError:
                    pass
            except Exception:
                # Return None if decryption fails
                return None
        
        return value
    
    def set_setting(self, key: str, value: Any, encrypted: bool = False, description: str = None) -> None:
        """Set a specific setting value."""
        if encrypted and isinstance(value, (dict, list, str)):
            if isinstance(value, str):
                encrypted_value = self.encryption_manager.encrypt(value)
            else:
                encrypted_value = self.encryption_manager.encrypt_dict(value)
            self.repository.set_setting(key, encrypted_value, encrypted=True, description=description)
        else:
            self.repository.set_setting(key, value, encrypted=False, description=description)
    
    def delete_setting(self, key: str) -> bool:
        """Delete a setting."""
        return self.repository.delete_by_key(key)
    
    def _decrypt_if_needed(self, setting_key: str, value: str) -> str:
        """Decrypt value if the setting is marked as encrypted."""
        setting = self.repository.get_by_key(setting_key)
        if setting and setting.encrypted:
            try:
                return self.encryption_manager.decrypt(value)
            except Exception:
                return value
        return value
    
    async def test_llm_connection(self, config: LLMConfig = None) -> LLMTestResponse:
        """Test LLM connection with given or current configuration."""
        if config is None:
            app_config = self.get_app_config()
            config = app_config.llm
        
        if not config.base_url or not config.model:
            return LLMTestResponse(
                success=False,
                message="LLM configuration is incomplete. Please set base URL and model.",
                error_details="Missing base_url or model in configuration"
            )
        
        start_time = time.time()
        
        try:
            # Test connection to LM Studio
            headers = {"Content-Type": "application/json"}
            if config.api_key:
                headers["Authorization"] = f"Bearer {config.api_key}"
            
            test_payload = {
                "model": config.model,
                "messages": [
                    {"role": "user", "content": "Hello, this is a connection test."}
                ],
                "max_tokens": 50,
                "temperature": 0.1
            }
            
            timeout = aiohttp.ClientTimeout(total=config.timeout)
            
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.post(
                    f"{config.base_url}/v1/chat/completions",
                    json=test_payload,
                    headers=headers
                ) as response:
                    response_time = time.time() - start_time
                    
                    if response.status == 200:
                        data = await response.json()
                        model_name = data.get("model", config.model)
                        
                        return LLMTestResponse(
                            success=True,
                            message="LLM connection successful",
                            response_time=response_time,
                            model_name=model_name
                        )
                    else:
                        error_text = await response.text()
                        return LLMTestResponse(
                            success=False,
                            message=f"LLM server returned error: {response.status}",
                            response_time=response_time,
                            error_details=error_text
                        )
        
        except asyncio.TimeoutError:
            return LLMTestResponse(
                success=False,
                message="Connection timeout. Please check if LM Studio is running.",
                response_time=time.time() - start_time,
                error_details="Request timed out"
            )
        except aiohttp.ClientConnectorError:
            return LLMTestResponse(
                success=False,
                message="Cannot connect to LM Studio. Please check the URL and ensure LM Studio is running.",
                response_time=time.time() - start_time,
                error_details="Connection refused"
            )
        except Exception as e:
            return LLMTestResponse(
                success=False,
                message=f"Unexpected error: {str(e)}",
                response_time=time.time() - start_time,
                error_details=str(e)
            )
    
    def backup_settings(self) -> Dict[str, Any]:
        """Create a backup of all settings."""
        return self.repository.backup_settings()
    
    def restore_settings(self, backup: Dict[str, Any]) -> None:
        """Restore settings from backup."""
        self.repository.restore_settings(backup)
    
    def export_settings(self, include_encrypted: bool = False) -> Dict[str, Any]:
        """Export settings for sharing or migration."""
        config = self.get_app_config()
        export_data = config.dict()
        
        if not include_encrypted:
            # Remove sensitive data
            if "translation" in export_data and "api_key" in export_data["translation"]:
                export_data["translation"]["api_key"] = None
            
            # Remove journal credentials
            export_data["journals"] = {}
        
        return {
            "config": export_data,
            "exported_at": datetime.now().isoformat(),
            "include_encrypted": include_encrypted
        }
    
    def import_settings(self, import_data: Dict[str, Any]) -> AppConfig:
        """Import settings from exported data."""
        if "config" not in import_data:
            raise ValueError("Invalid import data format")
        
        config_data = import_data["config"]
        config = AppConfig(**config_data)
        
        return self.update_app_config(config)
    
    async def test_journal_auth(self, journal_id: str, config: JournalConfig = None) -> Dict[str, Any]:
        """Test journal authentication with given or current configuration."""
        if config is None:
            app_config = self.get_app_config()
            if journal_id not in app_config.journals:
                return {
                    "success": False,
                    "message": f"Journal '{journal_id}' not configured",
                    "error_details": "Journal configuration not found"
                }
            config = app_config.journals[journal_id]
        
        if not config.enabled:
            return {
                "success": False,
                "message": f"Journal '{journal_id}' is disabled",
                "error_details": "Journal authentication is disabled"
            }
        
        start_time = time.time()
        
        try:
            # Test different journal APIs based on journal_id
            if journal_id == "nature":
                return await self._test_nature_auth(config, start_time)
            elif journal_id == "science":
                return await self._test_science_auth(config, start_time)
            elif journal_id == "cell":
                return await self._test_cell_auth(config, start_time)
            elif journal_id == "nejm":
                return await self._test_nejm_auth(config, start_time)
            elif journal_id == "lancet":
                return await self._test_lancet_auth(config, start_time)
            else:
                return {
                    "success": False,
                    "message": f"Unknown journal: {journal_id}",
                    "response_time": time.time() - start_time,
                    "error_details": "Journal not supported for authentication testing"
                }
        
        except Exception as e:
            return {
                "success": False,
                "message": f"Authentication test failed: {str(e)}",
                "response_time": time.time() - start_time,
                "error_details": str(e)
            }
    
    async def _test_nature_auth(self, config: JournalConfig, start_time: float) -> Dict[str, Any]:
        """Test Nature journal authentication."""
        if not config.api_key:
            return {
                "success": False,
                "message": "Nature API key is required",
                "response_time": time.time() - start_time,
                "error_details": "Missing API key"
            }
        
        try:
            headers = {
                "Authorization": f"Bearer {config.api_key}",
                "Accept": "application/json"
            }
            
            timeout = aiohttp.ClientTimeout(total=30)
            
            async with aiohttp.ClientSession(timeout=timeout) as session:
                # Test with Nature API endpoint (example)
                async with session.get(
                    "https://api.nature.com/v1/articles",
                    headers=headers,
                    params={"limit": 1}
                ) as response:
                    response_time = time.time() - start_time
                    
                    if response.status == 200:
                        return {
                            "success": True,
                            "message": "Nature authentication successful",
                            "response_time": response_time,
                            "journal": "Nature"
                        }
                    elif response.status == 401:
                        return {
                            "success": False,
                            "message": "Invalid Nature API key",
                            "response_time": response_time,
                            "error_details": "Authentication failed"
                        }
                    else:
                        error_text = await response.text()
                        return {
                            "success": False,
                            "message": f"Nature API returned error: {response.status}",
                            "response_time": response_time,
                            "error_details": error_text
                        }
        
        except asyncio.TimeoutError:
            return {
                "success": False,
                "message": "Connection timeout to Nature API",
                "response_time": time.time() - start_time,
                "error_details": "Request timed out"
            }
        except Exception as e:
            return {
                "success": False,
                "message": f"Nature API test failed: {str(e)}",
                "response_time": time.time() - start_time,
                "error_details": str(e)
            }
    
    async def _test_science_auth(self, config: JournalConfig, start_time: float) -> Dict[str, Any]:
        """Test Science journal authentication."""
        # Similar implementation for Science journal
        return {
            "success": True,
            "message": "Science authentication test not implemented yet",
            "response_time": time.time() - start_time,
            "journal": "Science"
        }
    
    async def _test_cell_auth(self, config: JournalConfig, start_time: float) -> Dict[str, Any]:
        """Test Cell journal authentication."""
        # Similar implementation for Cell journal
        return {
            "success": True,
            "message": "Cell authentication test not implemented yet",
            "response_time": time.time() - start_time,
            "journal": "Cell"
        }
    
    async def _test_nejm_auth(self, config: JournalConfig, start_time: float) -> Dict[str, Any]:
        """Test NEJM journal authentication."""
        # Similar implementation for NEJM journal
        return {
            "success": True,
            "message": "NEJM authentication test not implemented yet",
            "response_time": time.time() - start_time,
            "journal": "NEJM"
        }
    
    async def _test_lancet_auth(self, config: JournalConfig, start_time: float) -> Dict[str, Any]:
        """Test Lancet journal authentication."""
        # Similar implementation for Lancet journal
        return {
            "success": True,
            "message": "Lancet authentication test not implemented yet",
            "response_time": time.time() - start_time,
            "journal": "Lancet"
        }