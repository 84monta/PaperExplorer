"""
Pydantic schemas for Settings model and application configuration.
"""
from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime


class SettingsBase(BaseModel):
    """Base schema for Settings with common fields."""
    key: str = Field(..., min_length=1, max_length=255, description="Setting key")
    value: str = Field(..., description="Setting value (JSON string)")
    encrypted: bool = Field(default=False, description="Whether the value is encrypted")
    description: Optional[str] = Field(None, max_length=500, description="Setting description")


class SettingsCreate(SettingsBase):
    """Schema for creating a new setting."""
    pass


class SettingsUpdate(BaseModel):
    """Schema for updating an existing setting."""
    value: Optional[str] = None
    encrypted: Optional[bool] = None
    description: Optional[str] = Field(None, max_length=500)


class SettingsResponse(SettingsBase):
    """Schema for settings API responses."""
    id: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# Configuration schemas for specific settings

class AutoDownloadConfig(BaseModel):
    """Schema for auto download configuration."""
    enabled: bool = Field(default=True, description="Enable auto download")
    categories: List[str] = Field(
        default=["cs.AI", "cs.LG", "cs.CL"],
        description="ArXiv categories to auto download"
    )
    journals: List[str] = Field(
        default=["Nature", "Science"],
        description="Journals to auto download from"
    )
    days_back: int = Field(
        default=3,
        ge=1,
        le=30,
        description="Number of days back to search for new papers"
    )
    
    @validator('categories')
    def validate_categories(cls, v):
        """Validate ArXiv categories format."""
        valid_prefixes = ['cs', 'math', 'physics', 'q-bio', 'q-fin', 'stat']
        for category in v:
            if '.' not in category:
                continue
            prefix = category.split('.')[0]
            if prefix not in valid_prefixes:
                raise ValueError(f'Invalid category prefix: {prefix}')
        return v


class LLMConfig(BaseModel):
    """Schema for LLM service configuration."""
    provider: str = Field(default="lm_studio", description="LLM provider")
    base_url: str = Field(default="http://localhost:1234", description="LLM service base URL")
    model: str = Field(default="", description="Model name to use")
    api_key: Optional[str] = Field(None, description="API key if required")
    timeout: int = Field(default=60, ge=10, le=300, description="Request timeout in seconds")
    max_tokens: int = Field(default=2000, ge=100, le=8000, description="Maximum tokens in response")
    
    @validator('base_url')
    def validate_base_url(cls, v):
        """Validate base URL format."""
        if not v.startswith(('http://', 'https://')):
            raise ValueError('Base URL must start with http:// or https://')
        return v.rstrip('/')


class TranslationConfig(BaseModel):
    """Schema for translation service configuration."""
    enabled: bool = Field(default=True, description="Enable translation")
    provider: str = Field(default="google", description="Translation provider")
    api_key: Optional[str] = Field(None, description="Translation API key")
    target_language: str = Field(default="ja", description="Target language code")
    
    @validator('provider')
    def validate_provider(cls, v):
        """Validate translation provider."""
        valid_providers = ['google', 'deepl', 'azure', 'lm_studio']
        if v not in valid_providers:
            raise ValueError(f'Invalid provider: {v}. Valid providers: {valid_providers}')
        return v


class JournalConfig(BaseModel):
    """Schema for journal-specific configuration."""
    name: str = Field(..., description="Journal name")
    api_key: Optional[str] = Field(None, description="Journal API key")
    username: Optional[str] = Field(None, description="Journal username")
    token: Optional[str] = Field(None, description="Journal access token")
    info_url: str = Field(..., description="URL for authentication info")
    enabled: bool = Field(default=True, description="Enable this journal")


class AppConfig(BaseModel):
    """Schema for complete application configuration."""
    auto_download: AutoDownloadConfig = Field(default_factory=AutoDownloadConfig)
    llm: LLMConfig = Field(default_factory=LLMConfig)
    translation: TranslationConfig = Field(default_factory=TranslationConfig)
    journals: Dict[str, JournalConfig] = Field(default_factory=dict)
    
    class Config:
        schema_extra = {
            "example": {
                "auto_download": {
                    "enabled": True,
                    "categories": ["cs.AI", "cs.LG"],
                    "journals": ["Nature", "Science"],
                    "days_back": 3
                },
                "llm": {
                    "provider": "lm_studio",
                    "base_url": "http://localhost:1234",
                    "model": "llama-2-7b-chat",
                    "api_key": None
                },
                "translation": {
                    "enabled": True,
                    "provider": "google",
                    "api_key": "your-api-key",
                    "target_language": "ja"
                },
                "journals": {
                    "nature": {
                        "name": "Nature",
                        "api_key": "your-nature-api-key",
                        "info_url": "https://www.nature.com/developers",
                        "enabled": True
                    }
                }
            }
        }


class ConfigUpdateRequest(BaseModel):
    """Schema for configuration update requests."""
    config: AppConfig
    
    
class LLMTestResponse(BaseModel):
    """Schema for LLM connection test responses."""
    success: bool = Field(..., description="Whether the test was successful")
    message: str = Field(..., description="Test result message")
    response_time: Optional[float] = Field(None, description="Response time in seconds")
    model_name: Optional[str] = Field(None, description="Name of the LLM model")
    error_details: Optional[str] = Field(None, description="Error details if test failed")


class ConfigResponse(BaseModel):
    """Schema for configuration responses."""
    config: AppConfig
    updated_at: datetime
    
    class Config:
        from_attributes = True