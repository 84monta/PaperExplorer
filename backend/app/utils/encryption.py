"""
Encryption utilities for sensitive data like API keys and credentials.
"""
import os
import base64
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from typing import Optional
import json


class EncryptionManager:
    """Manages encryption and decryption of sensitive data."""
    
    def __init__(self, password: Optional[str] = None):
        """
        Initialize encryption manager.
        
        Args:
            password: Master password for encryption. If None, uses machine-specific key.
        """
        self._fernet = None
        self._password = password or self._get_machine_key()
        self._salt = self._get_or_create_salt()
    
    def _get_machine_key(self) -> str:
        """Generate a machine-specific key based on system information."""
        import platform
        import hashlib
        
        # Use system information to create a consistent key
        machine_info = f"{platform.node()}-{platform.system()}-{platform.processor()}"
        return hashlib.sha256(machine_info.encode()).hexdigest()[:32]
    
    def _get_or_create_salt(self) -> bytes:
        """Get or create encryption salt."""
        salt_file = os.path.join(os.path.dirname(__file__), "..", "..", "data", ".salt")
        
        # Create data directory if it doesn't exist
        os.makedirs(os.path.dirname(salt_file), exist_ok=True)
        
        if os.path.exists(salt_file):
            with open(salt_file, "rb") as f:
                return f.read()
        else:
            # Generate new salt
            salt = os.urandom(16)
            with open(salt_file, "wb") as f:
                f.write(salt)
            return salt
    
    def _get_fernet(self) -> Fernet:
        """Get or create Fernet instance for encryption."""
        if self._fernet is None:
            # Derive key from password and salt
            kdf = PBKDF2HMAC(
                algorithm=hashes.SHA256(),
                length=32,
                salt=self._salt,
                iterations=100000,
            )
            key = base64.urlsafe_b64encode(kdf.derive(self._password.encode()))
            self._fernet = Fernet(key)
        return self._fernet
    
    def encrypt(self, data: str) -> str:
        """
        Encrypt a string.
        
        Args:
            data: String to encrypt
            
        Returns:
            Base64 encoded encrypted string
        """
        if not data:
            return ""
        
        fernet = self._get_fernet()
        encrypted_data = fernet.encrypt(data.encode())
        return base64.urlsafe_b64encode(encrypted_data).decode()
    
    def decrypt(self, encrypted_data: str) -> str:
        """
        Decrypt a string.
        
        Args:
            encrypted_data: Base64 encoded encrypted string
            
        Returns:
            Decrypted string
            
        Raises:
            ValueError: If decryption fails
        """
        if not encrypted_data:
            return ""
        
        try:
            fernet = self._get_fernet()
            decoded_data = base64.urlsafe_b64decode(encrypted_data.encode())
            decrypted_data = fernet.decrypt(decoded_data)
            return decrypted_data.decode()
        except Exception as e:
            raise ValueError(f"Decryption failed: {e}")
    
    def encrypt_dict(self, data: dict) -> str:
        """
        Encrypt a dictionary by converting to JSON first.
        
        Args:
            data: Dictionary to encrypt
            
        Returns:
            Encrypted JSON string
        """
        json_str = json.dumps(data, ensure_ascii=False)
        return self.encrypt(json_str)
    
    def decrypt_dict(self, encrypted_data: str) -> dict:
        """
        Decrypt a dictionary from encrypted JSON string.
        
        Args:
            encrypted_data: Encrypted JSON string
            
        Returns:
            Decrypted dictionary
            
        Raises:
            ValueError: If decryption or JSON parsing fails
        """
        try:
            json_str = self.decrypt(encrypted_data)
            return json.loads(json_str)
        except (ValueError, json.JSONDecodeError) as e:
            raise ValueError(f"Failed to decrypt dictionary: {e}")
    
    def is_encrypted(self, data: str) -> bool:
        """
        Check if a string appears to be encrypted (base64 encoded).
        
        Args:
            data: String to check
            
        Returns:
            True if data appears to be encrypted
        """
        if not data:
            return False
        
        try:
            # Try to decode as base64
            decoded = base64.urlsafe_b64decode(data.encode())
            # If successful and reasonable length, likely encrypted
            return len(decoded) > 0
        except Exception:
            return False


# Global encryption manager instance
_encryption_manager = None


def get_encryption_manager() -> EncryptionManager:
    """Get global encryption manager instance."""
    global _encryption_manager
    if _encryption_manager is None:
        _encryption_manager = EncryptionManager()
    return _encryption_manager


def encrypt_value(value: str) -> str:
    """Encrypt a value using the global encryption manager."""
    return get_encryption_manager().encrypt(value)


def decrypt_value(encrypted_value: str) -> str:
    """Decrypt a value using the global encryption manager."""
    return get_encryption_manager().decrypt(encrypted_value)


def encrypt_credentials(credentials: dict) -> str:
    """Encrypt credentials dictionary."""
    return get_encryption_manager().encrypt_dict(credentials)


def decrypt_credentials(encrypted_credentials: str) -> dict:
    """Decrypt credentials dictionary."""
    return get_encryption_manager().decrypt_dict(encrypted_credentials)