"""
Database migration utilities for Academic Paper Manager.
"""
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session
from .database import engine, SessionLocal, create_tables
from .models import Settings
import logging

logger = logging.getLogger(__name__)


def init_database():
    """
    Initialize the database with tables and default settings.
    """
    try:
        # Create all tables
        create_tables()
        logger.info("Database tables created successfully")
        
        # Initialize default settings
        init_default_settings()
        logger.info("Default settings initialized")
        
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        raise


def init_default_settings():
    """
    Initialize default application settings if they don't exist.
    """
    db = SessionLocal()
    try:
        default_settings = Settings.get_default_settings()
        
        for key, config in default_settings.items():
            # Check if setting already exists
            existing = db.query(Settings).filter(Settings.key == key).first()
            if not existing:
                setting = Settings(
                    key=key,
                    encrypted=config["encrypted"],
                    description=config["description"]
                )
                setting.set_json_value(config["value"])
                db.add(setting)
        
        db.commit()
        logger.info("Default settings initialized successfully")
        
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to initialize default settings: {e}")
        raise
    finally:
        db.close()


def check_database_version():
    """
    Check if database schema is up to date.
    Returns True if up to date, False if migration needed.
    """
    try:
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        
        # Check if all required tables exist
        required_tables = ["papers", "qa_histories", "settings"]
        missing_tables = [table for table in required_tables if table not in tables]
        
        if missing_tables:
            logger.warning(f"Missing tables: {missing_tables}")
            return False
        
        # Check if settings table has required columns
        settings_columns = [col["name"] for col in inspector.get_columns("settings")]
        required_columns = ["id", "key", "value", "encrypted", "description", "created_at", "updated_at"]
        missing_columns = [col for col in required_columns if col not in settings_columns]
        
        if missing_columns:
            logger.warning(f"Missing columns in settings table: {missing_columns}")
            return False
        
        return True
        
    except Exception as e:
        logger.error(f"Database version check failed: {e}")
        return False


def migrate_database():
    """
    Perform database migration if needed.
    """
    try:
        if not check_database_version():
            logger.info("Database migration required")
            
            # For now, we'll just recreate tables
            # In production, you'd want more sophisticated migration logic
            create_tables()
            init_default_settings()
            
            logger.info("Database migration completed")
        else:
            logger.info("Database is up to date")
            
    except Exception as e:
        logger.error(f"Database migration failed: {e}")
        raise


def reset_database():
    """
    Reset the database by dropping and recreating all tables.
    WARNING: This will delete all data!
    """
    try:
        from .database import drop_tables
        
        logger.warning("Resetting database - all data will be lost!")
        drop_tables()
        init_database()
        logger.info("Database reset completed")
        
    except Exception as e:
        logger.error(f"Database reset failed: {e}")
        raise