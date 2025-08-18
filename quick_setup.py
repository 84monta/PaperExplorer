#!/usr/bin/env python3
"""
Quick setup script for Academic Paper Manager
Minimal setup to get the application running
"""

import os
import sys
import subprocess
from pathlib import Path

def run_command(command, cwd=None):
    """Run a command and return success status"""
    try:
        result = subprocess.run(
            command,
            cwd=cwd,
            shell=True,
            check=True,
            capture_output=True,
            text=True
        )
        return True, result.stdout
    except subprocess.CalledProcessError as e:
        return False, e.stderr

def main():
    """Quick setup function"""
    print("🚀 Academic Paper Manager - Quick Setup")
    print("=" * 50)
    
    # Create necessary directories
    directories = [
        Path("data"),
        Path("data/papers"),
        Path("data/config"),
        Path("backend/logs")
    ]
    
    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)
        print(f"✓ Created directory: {directory}")
    
    # Create .env file if it doesn't exist
    env_file = Path(".env")
    if not env_file.exists():
        env_content = """# Academic Paper Manager Configuration
DEBUG=false
DATABASE_URL=sqlite:///./data/database.db

# LM Studio Settings (adjust as needed)
LLM_BASE_URL=http://localhost:1234
LLM_MODEL=

# Translation (optional)
TRANSLATION_ENABLED=false
GOOGLE_TRANSLATE_API_KEY=

# Auto Download Settings
AUTO_DOWNLOAD_ENABLED=false
AUTO_DOWNLOAD_DAYS_BACK=3
"""
        env_file.write_text(env_content)
        print("✓ Created .env file")
    
    # Install Python dependencies with more flexible versions
    print("\n📦 Installing Python dependencies...")
    
    # Try to install with pip
    success, output = run_command(f"{sys.executable} -m pip install --upgrade pip")
    if success:
        print("✓ Updated pip")
    
    # Install core dependencies one by one to handle version conflicts
    core_deps = [
        "fastapi",
        "uvicorn[standard]",
        "sqlalchemy",
        "pydantic>=2.0.0",
        "pydantic-settings",
        "alembic",
        "aiofiles",
        "python-dotenv",
        "cryptography",
        "python-multipart",
        "httpx",
        "aiohttp"
    ]
    
    failed_deps = []
    for dep in core_deps:
        print(f"Installing {dep}...")
        success, output = run_command(f"{sys.executable} -m pip install {dep}")
        if success:
            print(f"✓ Installed {dep}")
        else:
            print(f"✗ Failed to install {dep}")
            failed_deps.append(dep)
    
    # Install optional dependencies
    optional_deps = [
        "arxiv",
        "biopython",
        "PyMuPDF",
        "pdfplumber",
        "deep-translator"
    ]
    
    print("\n📚 Installing optional dependencies...")
    for dep in optional_deps:
        print(f"Installing {dep}...")
        success, output = run_command(f"{sys.executable} -m pip install {dep}")
        if success:
            print(f"✓ Installed {dep}")
        else:
            print(f"⚠ Optional dependency {dep} failed to install (you can install it later)")
    
    # Try to install PyInstaller for building
    print("\n🔨 Installing build tools...")
    success, output = run_command(f"{sys.executable} -m pip install pyinstaller")
    if success:
        print("✓ Installed PyInstaller")
    else:
        print("⚠ PyInstaller installation failed (building executables won't work)")
    
    print("\n" + "=" * 50)
    
    if failed_deps:
        print("⚠ Some core dependencies failed to install:")
        for dep in failed_deps:
            print(f"  - {dep}")
        print("\nYou may need to install these manually or use a different Python version.")
    
    print("\n✅ Quick setup completed!")
    print("\nTo start the application:")
    print("  python main.py")
    print("\nTo access the web interface:")
    print("  Open http://localhost:8000 in your browser")
    
    # Check if we can import main modules
    print("\n🔍 Testing imports...")
    try:
        import fastapi
        print("✓ FastAPI available")
    except ImportError:
        print("✗ FastAPI not available")
    
    try:
        import uvicorn
        print("✓ Uvicorn available")
    except ImportError:
        print("✗ Uvicorn not available")
    
    try:
        import sqlalchemy
        print("✓ SQLAlchemy available")
    except ImportError:
        print("✗ SQLAlchemy not available")
    
    print("\n" + "=" * 50)

if __name__ == "__main__":
    main()