"""
API router for settings management.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Dict, Any
from ..database import get_db
from ..services.settings_service import SettingsService
from ..schemas.settings import (
    AppConfig, ConfigUpdateRequest, ConfigResponse, 
    LLMConfig, LLMTestResponse
)
from datetime import datetime


router = APIRouter(prefix="/api/settings", tags=["settings"])


def get_settings_service(db: Session = Depends(get_db)) -> SettingsService:
    """Dependency to get settings service."""
    return SettingsService(db)


@router.get("/", response_model=ConfigResponse)
async def get_settings(
    settings_service: SettingsService = Depends(get_settings_service)
):
    """Get current application configuration."""
    try:
        config = settings_service.get_app_config()
        return ConfigResponse(
            config=config,
            updated_at=datetime.now()
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get settings: {str(e)}"
        )


@router.put("/", response_model=ConfigResponse)
async def update_settings(
    request: ConfigUpdateRequest,
    settings_service: SettingsService = Depends(get_settings_service)
):
    """Update application configuration."""
    try:
        updated_config = settings_service.update_app_config(request.config)
        return ConfigResponse(
            config=updated_config,
            updated_at=datetime.now()
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to update settings: {str(e)}"
        )


@router.post("/test-llm", response_model=LLMTestResponse)
async def test_llm_connection(
    config: LLMConfig = None,
    settings_service: SettingsService = Depends(get_settings_service)
):
    """Test LLM connection with provided or current configuration."""
    try:
        result = await settings_service.test_llm_connection(config)
        return result
    except Exception as e:
        return LLMTestResponse(
            success=False,
            message=f"Test failed with error: {str(e)}",
            error_details=str(e)
        )


@router.get("/setting/{key}")
async def get_setting(
    key: str,
    decrypt: bool = True,
    settings_service: SettingsService = Depends(get_settings_service)
):
    """Get a specific setting by key."""
    try:
        value = settings_service.get_setting(key, decrypt=decrypt)
        if value is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Setting '{key}' not found"
            )
        return {"key": key, "value": value}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get setting: {str(e)}"
        )


@router.put("/setting/{key}")
async def set_setting(
    key: str,
    value: Dict[str, Any],
    settings_service: SettingsService = Depends(get_settings_service)
):
    """Set a specific setting by key."""
    try:
        setting_value = value.get("value")
        encrypted = value.get("encrypted", False)
        description = value.get("description")
        
        settings_service.set_setting(
            key=key,
            value=setting_value,
            encrypted=encrypted,
            description=description
        )
        
        return {"message": f"Setting '{key}' updated successfully"}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to set setting: {str(e)}"
        )


@router.delete("/setting/{key}")
async def delete_setting(
    key: str,
    settings_service: SettingsService = Depends(get_settings_service)
):
    """Delete a specific setting by key."""
    try:
        deleted = settings_service.delete_setting(key)
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Setting '{key}' not found"
            )
        return {"message": f"Setting '{key}' deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete setting: {str(e)}"
        )


@router.post("/backup")
async def backup_settings(
    settings_service: SettingsService = Depends(get_settings_service)
):
    """Create a backup of all settings."""
    try:
        backup = settings_service.backup_settings()
        return {
            "backup": backup,
            "created_at": datetime.now().isoformat(),
            "message": "Settings backup created successfully"
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create backup: {str(e)}"
        )


@router.post("/restore")
async def restore_settings(
    backup_data: Dict[str, Any],
    settings_service: SettingsService = Depends(get_settings_service)
):
    """Restore settings from backup."""
    try:
        backup = backup_data.get("backup")
        if not backup:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid backup data format"
            )
        
        settings_service.restore_settings(backup)
        return {"message": "Settings restored successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to restore settings: {str(e)}"
        )


@router.get("/export")
async def export_settings(
    include_encrypted: bool = False,
    settings_service: SettingsService = Depends(get_settings_service)
):
    """Export settings for sharing or migration."""
    try:
        export_data = settings_service.export_settings(include_encrypted=include_encrypted)
        return export_data
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to export settings: {str(e)}"
        )


@router.post("/import")
async def import_settings(
    import_data: Dict[str, Any],
    settings_service: SettingsService = Depends(get_settings_service)
):
    """Import settings from exported data."""
    try:
        config = settings_service.import_settings(import_data)
        return {
            "config": config,
            "message": "Settings imported successfully"
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to import settings: {str(e)}"
        )


@router.post("/initialize")
async def initialize_settings(
    settings_service: SettingsService = Depends(get_settings_service)
):
    """Initialize default settings."""
    try:
        settings_service.initialize_settings()
        config = settings_service.get_app_config()
        return {
            "config": config,
            "message": "Default settings initialized successfully"
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to initialize settings: {str(e)}"
        )


@router.post("/auto-download/start")
async def start_auto_download(
    db: Session = Depends(get_db)
):
    """Start automatic paper download process."""
    try:
        from ..services.auto_download_service import AutoDownloadService
        
        auto_service = AutoDownloadService(db)
        result = await auto_service.start_auto_download()
        
        return result
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start auto download: {str(e)}"
        )


@router.get("/auto-download/status")
async def get_auto_download_status(
    db: Session = Depends(get_db)
):
    """Get auto download status."""
    try:
        from ..services.auto_download_service import AutoDownloadService
        
        auto_service = AutoDownloadService(db)
        status_info = auto_service.get_auto_download_status()
        
        return status_info
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get auto download status: {str(e)}"
        )


@router.post("/auto-download/test")
async def test_auto_download_config(
    db: Session = Depends(get_db)
):
    """Test auto download configuration without actually downloading."""
    try:
        from ..services.auto_download_service import AutoDownloadService
        
        auto_service = AutoDownloadService(db)
        result = await auto_service.test_auto_download_config()
        
        return result
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to test auto download config: {str(e)}"
        )


@router.post("/test-journal/{journal_id}")
async def test_journal_auth(
    journal_id: str,
    settings_service: SettingsService = Depends(get_settings_service)
):
    """Test journal authentication for a specific journal."""
    try:
        result = await settings_service.test_journal_auth(journal_id)
        return result
    except Exception as e:
        return {
            "success": False,
            "message": f"Journal authentication test failed: {str(e)}",
            "error_details": str(e)
        }
