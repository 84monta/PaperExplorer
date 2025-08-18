"""
Settings model for storing application configuration and user preferences.
"""
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime
from sqlalchemy.sql import func
from ..database import Base
import json
from typing import Any, Dict


class Settings(Base):
    """
    Model for storing application settings and configuration.
    Supports both plain text and encrypted values.
    """
    __tablename__ = "settings"

    id = Column(Integer, primary_key=True, index=True)
    
    # Setting identification
    key = Column(String(255), nullable=False, unique=True, index=True)
    value = Column(Text, nullable=False)
    
    # Security and metadata
    encrypted = Column(Boolean, default=False, nullable=False)
    description = Column(String(500), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)
    
    def __repr__(self):
        return f"<Settings(key='{self.key}', encrypted={self.encrypted})>"
    
    def get_json_value(self) -> Dict[str, Any]:
        """
        Parse the value as JSON and return as dictionary.
        Returns empty dict if parsing fails.
        """
        try:
            return json.loads(self.value)
        except (json.JSONDecodeError, TypeError):
            return {}
    
    def set_json_value(self, data: Dict[str, Any]) -> None:
        """
        Set the value from a dictionary by converting to JSON.
        """
        self.value = json.dumps(data, ensure_ascii=False, indent=2)
    
    @classmethod
    def get_default_settings(cls) -> Dict[str, Dict[str, Any]]:
        """
        Get default application settings.
        """
        return {
            "auto_download": {
                "value": {
                    "enabled": True,
                    "categories": ["cs.AI", "cs.LG", "cs.CL"],
                    "journals": ["Nature", "Science"],
                    "days_back": 3
                },
                "encrypted": False,
                "description": "Auto download configuration"
            },
            "llm_config": {
                "value": {
                    "provider": "lm_studio",
                    "base_url": "http://localhost:1234",
                    "model": "",
                    "api_key": None
                },
                "encrypted": False,
                "description": "LLM service configuration"
            },
            "translation_config": {
                "value": {
                    "enabled": True,
                    "provider": "google",
                    "api_key": None
                },
                "encrypted": True,
                "description": "Translation service configuration"
            },
            "journal_auth": {
                "value": {},
                "encrypted": True,
                "description": "Journal authentication credentials"
            }
        }