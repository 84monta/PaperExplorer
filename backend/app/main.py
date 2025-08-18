"""
FastAPI application main module
"""

import os
import logging
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from .config import settings


def setup_logging():
    """Set up application logging."""
    log_dir = Path(__file__).parent.parent / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "app.log"

    # Configure logger
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    
    # Create a rotating file handler
    handler = TimedRotatingFileHandler(
        log_file, when="midnight", interval=1, backupCount=7, encoding="utf-8"
    )
    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    handler.setFormatter(formatter)
    
    # Add handler to the root logger
    if not logger.handlers:
        logger.addHandler(handler)

def create_app() -> FastAPI:
    """Create FastAPI application"""
    
    setup_logging()
    
    app = FastAPI(
        title=settings.app_name,
        description="学術論文管理・分析API",
        version=settings.app_version,
        debug=settings.debug
    )
    
    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # 本番環境では適切に設定
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Startup and shutdown events
    @app.on_event("startup")
    async def startup_event():
        """Initialize application on startup"""
        from .database import init_database
        from .services.auto_download_service import AutoDownloadService
        from .database import SessionLocal
        
        # Initialize database
        try:
            init_database()
            logging.info("Database initialized successfully")
        except Exception as e:
            logging.error(f"Database initialization failed: {e}", exc_info=True)
        
        # Start auto download if enabled
        try:
            db = SessionLocal()
            auto_service = AutoDownloadService(db)
            
            # Check if auto download is enabled and start background task
            status = auto_service.get_auto_download_status()
            if status.get("enabled", False):
                await auto_service.start_background_auto_download()
                logging.info("Background auto download task started")
            else:
                logging.info("Auto download is disabled, skipping start.")
            
            db.close()
        except Exception as e:
            logging.error(f"Failed to start auto download service: {e}", exc_info=True)
    
    @app.on_event("shutdown")
    async def shutdown_event():
        """Cleanup on application shutdown"""
        from .services.llm_service import cleanup_llm_service
        await cleanup_llm_service()
    
    # Health check endpoint
    @app.get("/api/health")
    async def health_check():
        return {
            "status": "ok",
            "app_name": settings.app_name,
            "version": settings.app_version,
            "message": "Academic Paper Manager API is running"
        }
    
    # Include routers
    from .routers import papers, search, qa
    from .routers import settings as settings_router
    
    app.include_router(papers.router, prefix="/api/papers", tags=["papers"])
    app.include_router(search.router, prefix="/api/search", tags=["search"])
    app.include_router(qa.router, prefix="/api/qa", tags=["qa"])
    app.include_router(settings_router.router, tags=["settings"])
    
    # Static files for frontend
    static_dir = Path(__file__).parent.parent.parent / "frontend" / "dist"
    if static_dir.exists():
        # Mount static assets
        app.mount("/assets", StaticFiles(directory=str(static_dir / "assets")), name="assets")
        
        # Debug page
        @app.get("/debug")
        async def serve_debug():
            debug_file = Path(__file__).parent.parent.parent / "debug.html"
            if debug_file.exists():
                return FileResponse(str(debug_file))
            else:
                return {"error": "Debug page not found"}
        
        # Serve index.html for all non-API routes (SPA routing)
        @app.get("/{full_path:path}")
        async def serve_spa(full_path: str):
            # If it's an API route, let it pass through
            if full_path.startswith("api/"):
                return {"error": "API endpoint not found"}
            
            # Special routes
            if full_path == "debug":
                debug_file = Path(__file__).parent.parent.parent / "debug.html"
                if debug_file.exists():
                    return FileResponse(str(debug_file))
            
            # For all other routes, serve index.html
            index_file = static_dir / "index.html"
            if index_file.exists():
                return FileResponse(str(index_file))
            else:
                return {"error": "Frontend not built", "message": "Run 'npm run build' in frontend directory"}
    else:
        @app.get("/")
        async def no_frontend():
            # Serve fallback HTML page
            fallback_file = Path(__file__).parent.parent.parent / "fallback.html"
            if fallback_file.exists():
                return FileResponse(str(fallback_file))
            else:
                return {
                    "message": "Academic Paper Manager API",
                    "status": "Frontend not available",
                    "api_docs": "/docs",
                    "health": "/api/health"
                }
    
    return app


# Create app instance
app = create_app()
