"""
Common Pydantic schemas for API responses and error handling.
"""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime


class ErrorResponse(BaseModel):
    """Schema for API error responses."""
    error: bool = Field(default=True, description="Indicates this is an error response")
    message: str = Field(..., description="Error message")
    code: str = Field(..., description="Error code")
    details: Optional[Dict[str, Any]] = Field(None, description="Additional error details")
    retry_after: Optional[int] = Field(None, description="Seconds to wait before retrying")
    timestamp: datetime = Field(default_factory=datetime.now, description="Error timestamp")


class SuccessResponse(BaseModel):
    """Schema for successful API responses."""
    success: bool = Field(default=True, description="Indicates successful operation")
    message: str = Field(..., description="Success message")
    data: Optional[Dict[str, Any]] = Field(None, description="Response data")
    timestamp: datetime = Field(default_factory=datetime.now, description="Response timestamp")


class ValidationErrorDetail(BaseModel):
    """Schema for validation error details."""
    field: str = Field(..., description="Field that failed validation")
    message: str = Field(..., description="Validation error message")
    value: Optional[Any] = Field(None, description="Invalid value")


class ValidationErrorResponse(ErrorResponse):
    """Schema for validation error responses."""
    code: str = Field(default="VALIDATION_ERROR")
    validation_errors: List[ValidationErrorDetail] = Field(
        default_factory=list,
        description="List of validation errors"
    )


class PaginationParams(BaseModel):
    """Schema for pagination parameters."""
    page: int = Field(default=1, ge=1, description="Page number")
    size: int = Field(default=20, ge=1, le=100, description="Items per page")
    
    @property
    def offset(self) -> int:
        """Calculate offset for database queries."""
        return (self.page - 1) * self.size


class PaginatedResponse(BaseModel):
    """Schema for paginated API responses."""
    items: List[Any] = Field(..., description="List of items")
    total: int = Field(..., description="Total number of items")
    page: int = Field(..., description="Current page number")
    size: int = Field(..., description="Items per page")
    pages: int = Field(..., description="Total number of pages")
    
    @classmethod
    def create(cls, items: List[Any], total: int, pagination: PaginationParams):
        """Create a paginated response."""
        pages = (total + pagination.size - 1) // pagination.size
        return cls(
            items=items,
            total=total,
            page=pagination.page,
            size=pagination.size,
            pages=pages
        )


class MessageResponse(BaseModel):
    """Schema for simple message responses."""
    message: str = Field(..., description="Response message")
    success: bool = Field(default=True, description="Operation success status")
    timestamp: datetime = Field(default_factory=datetime.now)


class StatusResponse(BaseModel):
    """Schema for application status responses."""
    status: str = Field(..., description="Application status")
    version: str = Field(..., description="Application version")
    database_connected: bool = Field(..., description="Database connection status")
    llm_connected: bool = Field(..., description="LLM service connection status")
    services: Dict[str, bool] = Field(default_factory=dict, description="Service status")
    uptime: float = Field(..., description="Application uptime in seconds")
    timestamp: datetime = Field(default_factory=datetime.now)