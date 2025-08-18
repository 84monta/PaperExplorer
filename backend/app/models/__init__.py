"""
SQLAlchemy models for Academic Paper Manager.
"""
from .paper import Paper
from .qa_history import QAHistory
from .settings import Settings

__all__ = ["Paper", "QAHistory", "Settings"]