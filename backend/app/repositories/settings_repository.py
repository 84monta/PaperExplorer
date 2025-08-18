"""
Repository for Settings model operations.
"""
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from ..models.settings import Settings

from .base import BaseRepository
import json


class SettingsRepository(BaseRepository[Settings]):
    """Repository for Settings model operations."""
    
    def __init__(self, db: Session):
        super().__init__(Settings, db)
    
    def get_by_key(self, key: str) -> Optional[Settings]:
        """Get setting by key."""
        return self.db.query(Settings).filter(Settings.key == key).first()
    
    def get_all_settings(self) -> Dict[str, Any]:
        """Get all settings as a dictionary."""
        settings = self.db.query(Settings).all()
        result = {}
        for setting in settings:
            try:
                result[setting.key] = json.loads(setting.value)
            except (json.JSONDecodeError, TypeError):
                result[setting.key] = setting.value
        return result
    
    def set_setting(self, key: str, value: Any, encrypted: bool = False, description: str = None) -> Settings:
        """Set a setting value. Creates new or updates existing."""
        # Convert value to JSON string if it's not already a string
        if isinstance(value, (dict, list)):
            json_value = json.dumps(value, ensure_ascii=False, indent=2)
        else:
            json_value = str(value)
        
        existing = self.get_by_key(key)
        if existing:
            existing.value = json_value
            existing.encrypted = encrypted
            if description is not None:
                existing.description = description
            self.db.commit()
            self.db.refresh(existing)
            return existing
        else:
            new_setting = Settings(
                key=key,
                value=json_value,
                encrypted=encrypted,
                description=description
            )
            self.db.add(new_setting)
            try:
                self.db.commit()
                self.db.refresh(new_setting)
                return new_setting
            except IntegrityError:
                self.db.rollback()
                raise ValueError(f"Setting with key '{key}' already exists")
    
    def delete_by_key(self, key: str) -> bool:
        """Delete setting by key. Returns True if deleted, False if not found."""
        setting = self.get_by_key(key)
        if setting:
            self.db.delete(setting)
            self.db.commit()
            return True
        return False
    
    def get_encrypted_settings(self) -> List[Settings]:
        """Get all encrypted settings."""
        return self.db.query(Settings).filter(Settings.encrypted == True).all()
    
    def initialize_default_settings(self) -> None:
        """Initialize default settings if they don't exist."""
        defaults = Settings.get_default_settings()
        
        for key, config in defaults.items():
            existing = self.get_by_key(key)
            if not existing:
                self.set_setting(
                    key=key,
                    value=config["value"],
                    encrypted=config["encrypted"],
                    description=config["description"]
                )
    
    def backup_settings(self) -> Dict[str, Any]:
        """Create a backup of all settings."""
        settings = self.db.query(Settings).all()
        backup = {}
        for setting in settings:
            backup[setting.key] = {
                "value": setting.value,
                "encrypted": setting.encrypted,
                "description": setting.description,
                "created_at": setting.created_at.isoformat(),
                "updated_at": setting.updated_at.isoformat()
            }
        return backup
    
    def restore_settings(self, backup: Dict[str, Any]) -> None:
        """Restore settings from backup."""
        for key, config in backup.items():
            try:
                # Parse the value if it's a JSON string
                value = config["value"]
                if isinstance(value, str):
                    try:
                        value = json.loads(value)
                    except json.JSONDecodeError:
                        pass  # Keep as string if not valid JSON
                
                self.set_setting(
                    key=key,
                    value=value,
                    encrypted=config.get("encrypted", False),
                    description=config.get("description")
                )
            except Exception as e:
                # Log error but continue with other settings
                print(f"Error restoring setting '{key}': {e}")