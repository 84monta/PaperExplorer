"""
Data Access Layer - Repository Pattern Implementation
"""

from .base import BaseRepository
from .paper_repository import PaperRepository
from .qa_repository import QARepository
from .settings_repository import SettingsRepository

__all__ = ["BaseRepository", "PaperRepository", "QARepository", "SettingsRepository"]