"""
Pydantic schemas for API request/response validation.
"""
from .paper import (
    PaperBase, PaperCreate, PaperUpdate, PaperResponse, 
    PaperSearchRequest, PaperSearchResponse, PaperDownloadRequest,
    PaperDownloadResponse
)
from .qa import (
    QAHistoryBase, QAHistoryCreate, QAHistoryUpdate, QAHistoryResponse,
    QARequest, QAResponse, QAHistoryListResponse, QATestRequest, QATestResponse
)
from .settings import (
    SettingsBase, SettingsCreate, SettingsUpdate, SettingsResponse,
    AutoDownloadConfig, LLMConfig, TranslationConfig, JournalConfig,
    AppConfig, ConfigUpdateRequest, ConfigResponse
)
from .common import (
    ErrorResponse, SuccessResponse, ValidationErrorDetail, ValidationErrorResponse,
    PaginationParams, PaginatedResponse, StatusResponse
)

__all__ = [
    # Paper schemas
    "PaperBase", "PaperCreate", "PaperUpdate", "PaperResponse",
    "PaperSearchRequest", "PaperSearchResponse", "PaperDownloadRequest",
    "PaperDownloadResponse",
    
    # QA schemas
    "QAHistoryBase", "QAHistoryCreate", "QAHistoryUpdate", "QAHistoryResponse",
    "QARequest", "QAResponse", "QAHistoryListResponse", "QATestRequest", "QATestResponse",
    
    # Settings schemas
    "SettingsBase", "SettingsCreate", "SettingsUpdate", "SettingsResponse",
    "AutoDownloadConfig", "LLMConfig", "TranslationConfig", "JournalConfig",
    "AppConfig", "ConfigUpdateRequest", "ConfigResponse",
    
    # Common schemas
    "ErrorResponse", "SuccessResponse", "ValidationErrorDetail", "ValidationErrorResponse",
    "PaginationParams", "PaginatedResponse", "StatusResponse"
]