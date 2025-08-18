"""
Tests for encryption utilities
"""
import pytest
import os
import tempfile
from unittest.mock import patch, mock_open
from backend.app.utils.encryption import (
    EncryptionManager,
    get_encryption_manager,
    encrypt_value,
    decrypt_value,
    encrypt_credentials,
    decrypt_credentials
)


class TestEncryptionManager:
    """Test cases for EncryptionManager."""
    
    def test_encrypt_decrypt_string(self):
        """Test basic string encryption and decryption."""
        manager = EncryptionManager("test_password")
        
        original = "This is a test string"
        encrypted = manager.encrypt(original)
        decrypted = manager.decrypt(encrypted)
        
        assert encrypted != original
        assert decrypted == original
        assert len(encrypted) > len(original)
    
    def test_encrypt_empty_string(self):
        """Test encrypting empty string."""
        manager = EncryptionManager("test_password")
        
        encrypted = manager.encrypt("")
        decrypted = manager.decrypt(encrypted)
        
        assert encrypted == ""
        assert decrypted == ""
    
    def test_encrypt_decrypt_dict(self):
        """Test dictionary encryption and decryption."""
        manager = EncryptionManager("test_password")
        
        original = {"key1": "value1", "key2": "value2", "nested": {"key3": "value3"}}
        encrypted = manager.encrypt_dict(original)
        decrypted = manager.decrypt_dict(encrypted)
        
        assert encrypted != str(original)
        assert decrypted == original
    
    def test_decrypt_invalid_data(self):
        """Test decrypting invalid data raises ValueError."""
        manager = EncryptionManager("test_password")
        
        with pytest.raises(ValueError, match="Decryption failed"):
            manager.decrypt("invalid_encrypted_data")
    
    def test_decrypt_dict_invalid_data(self):
        """Test decrypting invalid dict data raises ValueError."""
        manager = EncryptionManager("test_password")
        
        with pytest.raises(ValueError, match="Failed to decrypt dictionary"):
            manager.decrypt_dict("invalid_encrypted_data")
    
    def test_is_encrypted(self):
        """Test checking if data is encrypted."""
        manager = EncryptionManager("test_password")
        
        # Test with encrypted data
        encrypted = manager.encrypt("test data")
        assert manager.is_encrypted(encrypted) is True
        
        # Test with plain text
        assert manager.is_encrypted("plain text") is False
        
        # Test with empty string
        assert manager.is_encrypted("") is False
    
    def test_different_passwords_different_results(self):
        """Test that different passwords produce different encrypted results."""
        manager1 = EncryptionManager("password1")
        manager2 = EncryptionManager("password2")
        
        original = "test data"
        encrypted1 = manager1.encrypt(original)
        encrypted2 = manager2.encrypt(original)
        
        assert encrypted1 != encrypted2
    
    def test_same_password_consistent_decryption(self):
        """Test that same password can decrypt data consistently."""
        password = "test_password"
        original = "test data"
        
        # Encrypt with first manager
        manager1 = EncryptionManager(password)
        encrypted = manager1.encrypt(original)
        
        # Decrypt with second manager using same password
        manager2 = EncryptionManager(password)
        decrypted = manager2.decrypt(encrypted)
        
        assert decrypted == original
    
    @patch('os.path.exists')
    @patch('builtins.open', new_callable=mock_open)
    @patch('os.makedirs')
    def test_salt_file_creation(self, mock_makedirs, mock_file, mock_exists):
        """Test salt file creation when it doesn't exist."""
        mock_exists.return_value = False
        
        manager = EncryptionManager("test_password")
        
        # Should create directories and write salt file
        mock_makedirs.assert_called_once()
        mock_file.assert_called()
    
    @patch('os.path.exists')
    @patch('builtins.open', new_callable=mock_open, read_data=b'existing_salt_data')
    def test_salt_file_reading(self, mock_file, mock_exists):
        """Test reading existing salt file."""
        mock_exists.return_value = True
        
        manager = EncryptionManager("test_password")
        
        # Should read existing salt file
        mock_file.assert_called()
    
    @patch('platform.node', return_value='test_node')
    @patch('platform.system', return_value='test_system')
    @patch('platform.processor', return_value='test_processor')
    def test_machine_key_generation(self, mock_processor, mock_system, mock_node):
        """Test machine-specific key generation."""
        manager = EncryptionManager()  # No password provided, should use machine key
        
        # Should use system information to generate key
        mock_node.assert_called_once()
        mock_system.assert_called_once()
        mock_processor.assert_called_once()


class TestGlobalFunctions:
    """Test cases for global encryption functions."""
    
    def test_get_encryption_manager_singleton(self):
        """Test that get_encryption_manager returns singleton."""
        manager1 = get_encryption_manager()
        manager2 = get_encryption_manager()
        
        assert manager1 is manager2
    
    def test_encrypt_decrypt_value(self):
        """Test global encrypt/decrypt value functions."""
        original = "test value"
        encrypted = encrypt_value(original)
        decrypted = decrypt_value(encrypted)
        
        assert encrypted != original
        assert decrypted == original
    
    def test_encrypt_decrypt_credentials(self):
        """Test global encrypt/decrypt credentials functions."""
        credentials = {
            "username": "test_user",
            "password": "test_pass",
            "api_key": "test_key"
        }
        
        encrypted = encrypt_credentials(credentials)
        decrypted = decrypt_credentials(encrypted)
        
        assert encrypted != str(credentials)
        assert decrypted == credentials
    
    def test_encrypt_decrypt_credentials_empty(self):
        """Test encrypting empty credentials."""
        credentials = {}
        
        encrypted = encrypt_credentials(credentials)
        decrypted = decrypt_credentials(encrypted)
        
        assert decrypted == credentials
    
    def test_decrypt_invalid_credentials(self):
        """Test decrypting invalid credentials raises ValueError."""
        with pytest.raises(ValueError):
            decrypt_credentials("invalid_data")


class TestEncryptionIntegration:
    """Integration tests for encryption functionality."""
    
    def test_encrypt_decrypt_complex_data(self):
        """Test encrypting and decrypting complex nested data."""
        manager = EncryptionManager("test_password")
        
        complex_data = {
            "user_info": {
                "name": "Test User",
                "email": "test@example.com"
            },
            "api_keys": {
                "google": "google_api_key_123",
                "openai": "openai_api_key_456"
            },
            "settings": {
                "auto_download": True,
                "categories": ["cs.AI", "cs.LG"],
                "days_back": 7
            }
        }
        
        encrypted = manager.encrypt_dict(complex_data)
        decrypted = manager.decrypt_dict(encrypted)
        
        assert decrypted == complex_data
        assert isinstance(decrypted["user_info"], dict)
        assert isinstance(decrypted["api_keys"], dict)
        assert isinstance(decrypted["settings"], dict)
        assert decrypted["settings"]["categories"] == ["cs.AI", "cs.LG"]
    
    def test_multiple_encrypt_decrypt_cycles(self):
        """Test multiple encryption/decryption cycles."""
        manager = EncryptionManager("test_password")
        
        original = "test data for multiple cycles"
        
        # Perform multiple encrypt/decrypt cycles
        current = original
        for _ in range(5):
            encrypted = manager.encrypt(current)
            current = manager.decrypt(encrypted)
        
        assert current == original
    
    def test_unicode_string_encryption(self):
        """Test encrypting Unicode strings."""
        manager = EncryptionManager("test_password")
        
        unicode_text = "テスト文字列 🔒 encryption test"
        encrypted = manager.encrypt(unicode_text)
        decrypted = manager.decrypt(encrypted)
        
        assert decrypted == unicode_text