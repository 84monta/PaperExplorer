"""
Configuration management for Academic Paper Manager
"""

import os
from pathlib import Path
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings"""
    
    # Application
    app_name: str = "Academic Paper Manager"
    app_version: str = "1.0.0"
    debug: bool = False
    
    # Database
    database_url: str = Field(default="sqlite:///./data/database.db")
    
    # API Settings
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    
    # File Storage
    data_dir: Path = Field(default=Path("./data"))
    papers_dir: Path = Field(default=Path("./data/papers"))
    
    # External APIs
    arxiv_base_url: str = "http://export.arxiv.org/api/query"
    pubmed_base_url: str = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
    
    # LLM Settings
    llm_provider: str = "lm_studio"
    llm_base_url: str = "http://localhost:1234"
    llm_model: Optional[str] = None
    llm_api_key: Optional[str] = None
    
    # Translation
    translation_enabled: bool = False
    google_translate_api_key: Optional[str] = None
    
    # Auto Download
    auto_download_enabled: bool = False
    auto_download_days_back: int = 3
    auto_download_categories: list[str] = Field(default_factory=list)
    auto_download_journals: list[str] = Field(default_factory=list)
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Ensure directories exist
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.papers_dir.mkdir(parents=True, exist_ok=True)


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """Get application settings."""
    return settings