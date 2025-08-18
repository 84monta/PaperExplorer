"""
Tests for Settings API router
"""
import pytest
from unittest.mock import Mock, patch, AsyncMock
from fastapi.testclient import TestClient
from backend.app.main import create_app
from backend.app.schemas.settings import AppConfig, LLMConfig, LLMTestResponse
from backend.app.services.settings_service import SettingsService


@pytest.fixture
def client():
    """Create test client."""
    app = create_app()
    return TestClient(app)


@pytest.fixture
def mock_settings_service():
    """Mock settings service."""
    return Mock(spec=SettingsService)


class TestSettingsRouter:
    """Test cases for Settings API router."""
    
    def test_get_settings(self, client):
        """Test GET /api/settings/"""
        with patch('backend.app.routers.settings.get_db') as mock_get_db:
            with patch('backend.app.routers.settings.SettingsService') as mock_service_class:
                mock_db = Mock()
                mock_get_db.return_value = mock_db
                
                mock_service = Mock()
                mock_config = AppConfig()
                mock_service.get_app_config.return_value = mock_config
                mock_service_class.return_value = mock_service
                
                response = client.get("/api/settings/")
                
                assert response.status_code == 200
                data = response.json()
                assert "config" in data
                assert "updated_at" in data
    
    def test_update_settings(self, client):
        """Test PUT /api/settings/"""
        with patch('backend.app.routers.settings.get_settings_service') as mock_get_service:
            mock_service = Mock()
            mock_config = AppConfig()
            mock_service.update_app_config.return_value = mock_config
            mock_get_service.return_value = mock_service
            
            request_data = {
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
                        "model": "test-model",
                        "timeout": 60,
                        "max_tokens": 2000
                    },
                    "translation": {
                        "enabled": True,
                        "provider": "google",
                        "target_language": "ja"
                    },
                    "journals": {}
                }
            }
            
            response = client.put("/api/settings/", json=request_data)
            
            assert response.status_code == 200
            data = response.json()
            assert "config" in data
            assert "updated_at" in data
    
    def test_test_llm_connection(self, client):
        """Test POST /api/settings/test-llm"""
        with patch('backend.app.routers.settings.get_settings_service') as mock_get_service:
            mock_service = Mock()
            mock_result = LLMTestResponse(
                success=True,
                message="Connection successful",
                response_time=0.5,
                model_name="test-model"
            )
            mock_service.test_llm_connection = AsyncMock(return_value=mock_result)
            mock_get_service.return_value = mock_service
            
            response = client.post("/api/settings/test-llm")
            
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert data["message"] == "Connection successful"
            assert data["model_name"] == "test-model"
    
    def test_test_llm_connection_with_config(self, client):
        """Test POST /api/settings/test-llm with custom config"""
        with patch('backend.app.routers.settings.get_settings_service') as mock_get_service:
            mock_service = Mock()
            mock_result = LLMTestResponse(
                success=True,
                message="Connection successful",
                response_time=0.3
            )
            mock_service.test_llm_connection = AsyncMock(return_value=mock_result)
            mock_get_service.return_value = mock_service
            
            config_data = {
                "provider": "lm_studio",
                "base_url": "http://localhost:1234",
                "model": "custom-model",
                "timeout": 30,
                "max_tokens": 1000
            }
            
            response = client.post("/api/settings/test-llm", json=config_data)
            
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
    
    def test_get_setting(self, client):
        """Test GET /api/settings/setting/{key}"""
        with patch('backend.app.routers.settings.get_settings_service') as mock_get_service:
            mock_service = Mock()
            mock_service.get_setting.return_value = {"test": "value"}
            mock_get_service.return_value = mock_service
            
            response = client.get("/api/settings/setting/test_key")
            
            assert response.status_code == 200
            data = response.json()
            assert data["key"] == "test_key"
            assert data["value"] == {"test": "value"}
    
    def test_get_setting_not_found(self, client):
        """Test GET /api/settings/setting/{key} when setting not found"""
        with patch('backend.app.routers.settings.get_settings_service') as mock_get_service:
            mock_service = Mock()
            mock_service.get_setting.return_value = None
            mock_get_service.return_value = mock_service
            
            response = client.get("/api/settings/setting/nonexistent")
            
            assert response.status_code == 404
            data = response.json()
            assert "not found" in data["detail"]
    
    def test_set_setting(self, client):
        """Test PUT /api/settings/setting/{key}"""
        with patch('backend.app.routers.settings.get_settings_service') as mock_get_service:
            mock_service = Mock()
            mock_get_service.return_value = mock_service
            
            request_data = {
                "value": {"test": "new_value"},
                "encrypted": False,
                "description": "Test setting"
            }
            
            response = client.put("/api/settings/setting/test_key", json=request_data)
            
            assert response.status_code == 200
            data = response.json()
            assert "updated successfully" in data["message"]
            
            mock_service.set_setting.assert_called_once_with(
                key="test_key",
                value={"test": "new_value"},
                encrypted=False,
                description="Test setting"
            )
    
    def test_delete_setting(self, client):
        """Test DELETE /api/settings/setting/{key}"""
        with patch('backend.app.routers.settings.get_settings_service') as mock_get_service:
            mock_service = Mock()
            mock_service.delete_setting.return_value = True
            mock_get_service.return_value = mock_service
            
            response = client.delete("/api/settings/setting/test_key")
            
            assert response.status_code == 200
            data = response.json()
            assert "deleted successfully" in data["message"]
    
    def test_delete_setting_not_found(self, client):
        """Test DELETE /api/settings/setting/{key} when setting not found"""
        with patch('backend.app.routers.settings.get_settings_service') as mock_get_service:
            mock_service = Mock()
            mock_service.delete_setting.return_value = False
            mock_get_service.return_value = mock_service
            
            response = client.delete("/api/settings/setting/nonexistent")
            
            assert response.status_code == 404
            data = response.json()
            assert "not found" in data["detail"]
    
    def test_backup_settings(self, client):
        """Test POST /api/settings/backup"""
        with patch('backend.app.routers.settings.get_settings_service') as mock_get_service:
            mock_service = Mock()
            mock_backup = {"test_key": {"value": "test_value"}}
            mock_service.backup_settings.return_value = mock_backup
            mock_get_service.return_value = mock_service
            
            response = client.post("/api/settings/backup")
            
            assert response.status_code == 200
            data = response.json()
            assert "backup" in data
            assert "created_at" in data
            assert data["backup"] == mock_backup
    
    def test_restore_settings(self, client):
        """Test POST /api/settings/restore"""
        with patch('backend.app.routers.settings.get_settings_service') as mock_get_service:
            mock_service = Mock()
            mock_get_service.return_value = mock_service
            
            request_data = {
                "backup": {"test_key": {"value": "test_value"}}
            }
            
            response = client.post("/api/settings/restore", json=request_data)
            
            assert response.status_code == 200
            data = response.json()
            assert "restored successfully" in data["message"]
    
    def test_export_settings(self, client):
        """Test GET /api/settings/export"""
        with patch('backend.app.routers.settings.get_settings_service') as mock_get_service:
            mock_service = Mock()
            mock_export = {
                "config": {"test": "config"},
                "exported_at": "2024-01-01T00:00:00",
                "include_encrypted": False
            }
            mock_service.export_settings.return_value = mock_export
            mock_get_service.return_value = mock_service
            
            response = client.get("/api/settings/export")
            
            assert response.status_code == 200
            data = response.json()
            assert data == mock_export
    
    def test_import_settings(self, client):
        """Test POST /api/settings/import"""
        with patch('backend.app.routers.settings.get_settings_service') as mock_get_service:
            mock_service = Mock()
            mock_config = AppConfig()
            mock_service.import_settings.return_value = mock_config
            mock_get_service.return_value = mock_service
            
            request_data = {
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
            
            response = client.post("/api/settings/import", json=request_data)
            
            assert response.status_code == 200
            data = response.json()
            assert "imported successfully" in data["message"]
            assert "config" in data
    
    def test_initialize_settings(self, client):
        """Test POST /api/settings/initialize"""
        with patch('backend.app.routers.settings.get_settings_service') as mock_get_service:
            mock_service = Mock()
            mock_config = AppConfig()
            mock_service.get_app_config.return_value = mock_config
            mock_get_service.return_value = mock_service
            
            response = client.post("/api/settings/initialize")
            
            assert response.status_code == 200
            data = response.json()
            assert "initialized successfully" in data["message"]
            assert "config" in data
            
            mock_service.initialize_settings.assert_called_once()