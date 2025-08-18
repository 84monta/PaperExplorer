"""
Tests for SettingsService
"""
import pytest
from unittest.mock import Mock, patch, AsyncMock
from sqlalchemy.orm import Session
from backend.app.services.settings_service import SettingsService
from backend.app.schemas.settings import AppConfig, LLMConfig, AutoDownloadConfig
from backend.app.repositories.settings_repository import SettingsRepository
from backend.app.models.settings import Settings


@pytest.fixture
def mock_db():
    """Mock database session."""
    return Mock(spec=Session)


@pytest.fixture
def mock_repository():
    """Mock settings repository."""
    return Mock(spec=SettingsRepository)


@pytest.fixture
def settings_service(mock_db):
    """Create SettingsService instance with mocked dependencies."""
    with patch('backend.app.services.settings_service.SettingsRepository') as mock_repo_class:
        mock_repo = Mock(spec=SettingsRepository)
        mock_repo_class.return_value = mock_repo
        
        service = SettingsService(mock_db)
        service.repository = mock_repo
        return service


class TestSettingsService:
    """Test cases for SettingsService."""
    
    def test_initialize_settings(self, settings_service):
        """Test settings initialization."""
        settings_service.initialize_settings()
        settings_service.repository.initialize_default_settings.assert_called_once()
    
    def test_get_app_config_default(self, settings_service):
        """Test getting default app configuration."""
        # Mock repository response
        settings_service.repository.get_all_settings.return_value = {
            "auto_download": {
                "enabled": True,
                "categories": ["cs.AI"],
                "journals": ["Nature"],
                "days_back": 3
            },
            "llm_config": {
                "provider": "lm_studio",
                "base_url": "http://localhost:1234",
                "model": "test-model"
            },
            "translation_config": {
                "enabled": True,
                "provider": "google"
            },
            "journal_auth": {}
        }
        
        config = settings_service.get_app_config()
        
        assert isinstance(config, AppConfig)
        assert config.auto_download.enabled is True
        assert config.llm.provider == "lm_studio"
        assert config.translation.enabled is True
    
    def test_update_app_config(self, settings_service):
        """Test updating app configuration."""
        # Create test config
        config = AppConfig(
            auto_download=AutoDownloadConfig(
                enabled=False,
                categories=["cs.LG"],
                journals=["Science"],
                days_back=5
            ),
            llm=LLMConfig(
                provider="lm_studio",
                base_url="http://localhost:1234",
                model="updated-model"
            )
        )
        
        # Mock the get_app_config call that happens after update
        settings_service.repository.get_all_settings.return_value = {
            "auto_download": config.auto_download.dict(),
            "llm_config": config.llm.dict(),
            "translation_config": config.translation.dict(),
            "journal_auth": {}
        }
        
        result = settings_service.update_app_config(config)
        
        # Verify repository calls
        assert settings_service.repository.set_setting.call_count >= 3
        assert isinstance(result, AppConfig)
    
    def test_get_setting(self, settings_service):
        """Test getting a specific setting."""
        mock_setting = Mock()
        mock_setting.value = '{"test": "value"}'
        mock_setting.encrypted = False
        
        settings_service.repository.get_by_key.return_value = mock_setting
        
        result = settings_service.get_setting("test_key")
        
        assert result == {"test": "value"}
        settings_service.repository.get_by_key.assert_called_once_with("test_key")
    
    def test_get_setting_not_found(self, settings_service):
        """Test getting a non-existent setting."""
        settings_service.repository.get_by_key.return_value = None
        
        result = settings_service.get_setting("nonexistent")
        
        assert result is None
    
    def test_set_setting(self, settings_service):
        """Test setting a value."""
        settings_service.set_setting("test_key", {"test": "value"}, encrypted=False)
        
        settings_service.repository.set_setting.assert_called_once_with(
            "test_key", {"test": "value"}, encrypted=False, description=None
        )
    
    def test_delete_setting(self, settings_service):
        """Test deleting a setting."""
        settings_service.repository.delete_by_key.return_value = True
        
        result = settings_service.delete_setting("test_key")
        
        assert result is True
        settings_service.repository.delete_by_key.assert_called_once_with("test_key")
    
    @pytest.mark.asyncio
    async def test_test_llm_connection_success(self, settings_service):
        """Test successful LLM connection test."""
        config = LLMConfig(
            provider="lm_studio",
            base_url="http://localhost:1234",
            model="test-model",
            timeout=30
        )
        
        # Mock aiohttp response
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.json.return_value = {"model": "test-model"}
        
        mock_session = AsyncMock()
        mock_session.post.return_value.__aenter__.return_value = mock_response
        
        with patch('aiohttp.ClientSession', return_value=mock_session):
            result = await settings_service.test_llm_connection(config)
        
        assert result.success is True
        assert result.model_name == "test-model"
        assert "successful" in result.message
    
    @pytest.mark.asyncio
    async def test_test_llm_connection_incomplete_config(self, settings_service):
        """Test LLM connection test with incomplete config."""
        config = LLMConfig(
            provider="lm_studio",
            base_url="",  # Missing base URL
            model="test-model"
        )
        
        result = await settings_service.test_llm_connection(config)
        
        assert result.success is False
        assert "incomplete" in result.message.lower()
    
    @pytest.mark.asyncio
    async def test_test_llm_connection_error(self, settings_service):
        """Test LLM connection test with connection error."""
        config = LLMConfig(
            provider="lm_studio",
            base_url="http://localhost:1234",
            model="test-model"
        )
        
        with patch('aiohttp.ClientSession') as mock_session_class:
            mock_session_class.side_effect = Exception("Connection failed")
            
            result = await settings_service.test_llm_connection(config)
        
        assert result.success is False
        assert "Connection failed" in result.error_details
    
    def test_backup_settings(self, settings_service):
        """Test settings backup."""
        expected_backup = {"test_key": {"value": "test_value"}}
        settings_service.repository.backup_settings.return_value = expected_backup
        
        result = settings_service.backup_settings()
        
        assert result == expected_backup
        settings_service.repository.backup_settings.assert_called_once()
    
    def test_restore_settings(self, settings_service):
        """Test settings restore."""
        backup_data = {"test_key": {"value": "test_value"}}
        
        settings_service.restore_settings(backup_data)
        
        settings_service.repository.restore_settings.assert_called_once_with(backup_data)
    
    def test_export_settings(self, settings_service):
        """Test settings export."""
        # Mock get_app_config
        mock_config = AppConfig()
        settings_service.repository.get_all_settings.return_value = {
            "auto_download": mock_config.auto_download.dict(),
            "llm_config": mock_config.llm.dict(),
            "translation_config": mock_config.translation.dict(),
            "journal_auth": {}
        }
        
        result = settings_service.export_settings(include_encrypted=False)
        
        assert "config" in result
        assert "exported_at" in result
        assert result["include_encrypted"] is False
    
    def test_import_settings(self, settings_service):
        """Test settings import."""
        import_data = {
            "config": {
                "auto_download": {
                    "enabled": True,
                    "categories": ["cs.AI"],
                    "journals": ["Nature"],
                    "days_back": 3
                },
                "llm": {
                    "provider": "lm_studio",
                    "base_url": "http://localhost:1234",
                    "model": "test-model"
                },
                "translation": {
                    "enabled": True,
                    "provider": "google"
                },
                "journals": {}
            }
        }
        
        # Mock the get_app_config call that happens after update
        settings_service.repository.get_all_settings.return_value = {
            "auto_download": import_data["config"]["auto_download"],
            "llm_config": import_data["config"]["llm"],
            "translation_config": import_data["config"]["translation"],
            "journal_auth": {}
        }
        
        result = settings_service.import_settings(import_data)
        
        assert isinstance(result, AppConfig)
        # Verify that set_setting was called for each config section
        assert settings_service.repository.set_setting.call_count >= 3