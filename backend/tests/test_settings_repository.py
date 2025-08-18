"""
Tests for SettingsRepository
"""
import pytest
from unittest.mock import Mock, MagicMock
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from backend.app.repositories.settings_repository import SettingsRepository
from backend.app.models.settings import Settings
import json


@pytest.fixture
def mock_db():
    """Mock database session."""
    return Mock(spec=Session)


@pytest.fixture
def settings_repository(mock_db):
    """Create SettingsRepository instance with mocked database."""
    return SettingsRepository(mock_db)


class TestSettingsRepository:
    """Test cases for SettingsRepository."""
    
    def test_get_by_key_found(self, settings_repository, mock_db):
        """Test getting setting by key when it exists."""
        mock_setting = Mock()
        mock_setting.key = "test_key"
        mock_setting.value = "test_value"
        
        mock_db.query.return_value.filter.return_value.first.return_value = mock_setting
        
        result = settings_repository.get_by_key("test_key")
        
        assert result == mock_setting
        mock_db.query.assert_called_once_with(Settings)
    
    def test_get_by_key_not_found(self, settings_repository, mock_db):
        """Test getting setting by key when it doesn't exist."""
        mock_db.query.return_value.filter.return_value.first.return_value = None
        
        result = settings_repository.get_by_key("nonexistent_key")
        
        assert result is None
    
    def test_get_all_settings(self, settings_repository, mock_db):
        """Test getting all settings as dictionary."""
        mock_settings = [
            Mock(key="key1", value='{"test": "value1"}'),
            Mock(key="key2", value='{"test": "value2"}'),
            Mock(key="key3", value="plain_string")
        ]
        
        mock_db.query.return_value.all.return_value = mock_settings
        
        result = settings_repository.get_all_settings()
        
        expected = {
            "key1": {"test": "value1"},
            "key2": {"test": "value2"},
            "key3": "plain_string"
        }
        assert result == expected
    
    def test_set_setting_new(self, settings_repository, mock_db):
        """Test setting a new setting."""
        mock_db.query.return_value.filter.return_value.first.return_value = None
        
        result = settings_repository.set_setting(
            key="new_key",
            value={"test": "value"},
            encrypted=True,
            description="Test setting"
        )
        
        mock_db.add.assert_called_once()
        mock_db.commit.assert_called_once()
        mock_db.refresh.assert_called_once()
    
    def test_set_setting_update_existing(self, settings_repository, mock_db):
        """Test updating an existing setting."""
        mock_existing = Mock()
        mock_existing.key = "existing_key"
        mock_db.query.return_value.filter.return_value.first.return_value = mock_existing
        
        result = settings_repository.set_setting(
            key="existing_key",
            value={"updated": "value"},
            encrypted=False,
            description="Updated description"
        )
        
        assert mock_existing.value == '{\n  "updated": "value"\n}'
        assert mock_existing.encrypted is False
        assert mock_existing.description == "Updated description"
        mock_db.commit.assert_called_once()
        mock_db.refresh.assert_called_once_with(mock_existing)
    
    def test_set_setting_string_value(self, settings_repository, mock_db):
        """Test setting a string value."""
        mock_db.query.return_value.filter.return_value.first.return_value = None
        
        settings_repository.set_setting(
            key="string_key",
            value="simple string",
            encrypted=False
        )
        
        # Verify that add was called with a Settings object
        call_args = mock_db.add.call_args[0][0]
        assert isinstance(call_args, Settings)
        assert call_args.value == "simple string"
    
    def test_set_setting_integrity_error(self, settings_repository, mock_db):
        """Test handling IntegrityError when setting fails."""
        mock_db.query.return_value.filter.return_value.first.return_value = None
        mock_db.commit.side_effect = IntegrityError("", "", "")
        
        with pytest.raises(ValueError, match="already exists"):
            settings_repository.set_setting("duplicate_key", "value")
        
        mock_db.rollback.assert_called_once()
    
    def test_delete_by_key_found(self, settings_repository, mock_db):
        """Test deleting existing setting."""
        mock_setting = Mock()
        mock_db.query.return_value.filter.return_value.first.return_value = mock_setting
        
        result = settings_repository.delete_by_key("test_key")
        
        assert result is True
        mock_db.delete.assert_called_once_with(mock_setting)
        mock_db.commit.assert_called_once()
    
    def test_delete_by_key_not_found(self, settings_repository, mock_db):
        """Test deleting non-existent setting."""
        mock_db.query.return_value.filter.return_value.first.return_value = None
        
        result = settings_repository.delete_by_key("nonexistent_key")
        
        assert result is False
        mock_db.delete.assert_not_called()
        mock_db.commit.assert_not_called()
    
    def test_get_encrypted_settings(self, settings_repository, mock_db):
        """Test getting all encrypted settings."""
        mock_encrypted_settings = [Mock(), Mock()]
        mock_db.query.return_value.filter.return_value.all.return_value = mock_encrypted_settings
        
        result = settings_repository.get_encrypted_settings()
        
        assert result == mock_encrypted_settings
        mock_db.query.assert_called_with(Settings)
    
    def test_initialize_default_settings(self, settings_repository, mock_db):
        """Test initializing default settings."""
        # Mock that no settings exist initially
        mock_db.query.return_value.filter.return_value.first.return_value = None
        
        settings_repository.initialize_default_settings()
        
        # Should call set_setting for each default setting
        expected_calls = len(Settings.get_default_settings())
        assert mock_db.add.call_count == expected_calls
    
    def test_initialize_default_settings_skip_existing(self, settings_repository, mock_db):
        """Test that existing settings are not overwritten during initialization."""
        # Mock that some settings already exist
        def mock_get_by_key(key):
            if key == "auto_download":
                return Mock()  # Existing setting
            return None  # Non-existing setting
        
        settings_repository.get_by_key = Mock(side_effect=mock_get_by_key)
        
        settings_repository.initialize_default_settings()
        
        # Should only add settings that don't exist
        expected_calls = len(Settings.get_default_settings()) - 1  # Minus the existing one
        assert mock_db.add.call_count == expected_calls
    
    def test_backup_settings(self, settings_repository, mock_db):
        """Test creating settings backup."""
        from datetime import datetime
        
        mock_settings = [
            Mock(
                key="key1",
                value='{"test": "value1"}',
                encrypted=False,
                description="Test setting 1",
                created_at=datetime(2024, 1, 1),
                updated_at=datetime(2024, 1, 2)
            ),
            Mock(
                key="key2",
                value="plain_value",
                encrypted=True,
                description="Test setting 2",
                created_at=datetime(2024, 1, 3),
                updated_at=datetime(2024, 1, 4)
            )
        ]
        
        mock_db.query.return_value.all.return_value = mock_settings
        
        result = settings_repository.backup_settings()
        
        expected = {
            "key1": {
                "value": '{"test": "value1"}',
                "encrypted": False,
                "description": "Test setting 1",
                "created_at": "2024-01-01T00:00:00",
                "updated_at": "2024-01-02T00:00:00"
            },
            "key2": {
                "value": "plain_value",
                "encrypted": True,
                "description": "Test setting 2",
                "created_at": "2024-01-03T00:00:00",
                "updated_at": "2024-01-04T00:00:00"
            }
        }
        
        assert result == expected
    
    def test_restore_settings(self, settings_repository, mock_db):
        """Test restoring settings from backup."""
        backup_data = {
            "key1": {
                "value": '{"test": "value1"}',
                "encrypted": False,
                "description": "Test setting 1"
            },
            "key2": {
                "value": "plain_value",
                "encrypted": True,
                "description": "Test setting 2"
            }
        }
        
        # Mock that no settings exist initially
        mock_db.query.return_value.filter.return_value.first.return_value = None
        
        settings_repository.restore_settings(backup_data)
        
        # Should call add for each setting in backup
        assert mock_db.add.call_count == len(backup_data)
    
    def test_restore_settings_with_json_parsing(self, settings_repository, mock_db):
        """Test restoring settings with JSON value parsing."""
        backup_data = {
            "json_setting": {
                "value": '{"parsed": "json"}',
                "encrypted": False,
                "description": "JSON setting"
            }
        }
        
        # Mock that no settings exist initially
        mock_db.query.return_value.filter.return_value.first.return_value = None
        
        settings_repository.restore_settings(backup_data)
        
        # Verify that the JSON was parsed and set correctly
        mock_db.add.assert_called_once()
        call_args = mock_db.add.call_args[0][0]
        assert isinstance(call_args, Settings)
    
    def test_restore_settings_error_handling(self, settings_repository, mock_db):
        """Test that restore continues even if individual settings fail."""
        backup_data = {
            "good_setting": {
                "value": "good_value",
                "encrypted": False
            },
            "bad_setting": {
                "value": None,  # This might cause an error
                "encrypted": False
            }
        }
        
        # Mock that no settings exist initially
        mock_db.query.return_value.filter.return_value.first.return_value = None
        
        # Mock set_setting to raise error for bad_setting
        def mock_set_setting(key, value, encrypted=False, description=None):
            if key == "bad_setting":
                raise Exception("Test error")
        
        settings_repository.set_setting = Mock(side_effect=mock_set_setting)
        
        # Should not raise exception, but continue processing
        settings_repository.restore_settings(backup_data)
        
        # Should have attempted to set both settings
        assert settings_repository.set_setting.call_count == 2