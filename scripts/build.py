#!/usr/bin/env python3
"""
Build script for Academic Paper Manager
Creates executable files for different platforms using PyInstaller
"""

import os
import sys
import shutil
import subprocess
import platform
from pathlib import Path

# Project root directory
PROJECT_ROOT = Path(__file__).parent.parent
BACKEND_DIR = PROJECT_ROOT / "backend"
FRONTEND_DIR = PROJECT_ROOT / "frontend"
DIST_DIR = PROJECT_ROOT / "dist"
BUILD_DIR = PROJECT_ROOT / "build"

def run_command(command, cwd=None, check=True):
    """Run a shell command and return the result."""
    print(f"Running: {command}")
    if cwd:
        print(f"Working directory: {cwd}")
    
    result = subprocess.run(
        command,
        shell=True,
        cwd=cwd,
        capture_output=True,
        text=True,
        check=check
    )
    
    if result.stdout:
        print(result.stdout)
    if result.stderr:
        print(result.stderr)
    
    return result

def clean_build_directories():
    """Clean previous build artifacts."""
    print("Cleaning build directories...")
    
    directories_to_clean = [DIST_DIR, BUILD_DIR]
    for directory in directories_to_clean:
        if directory.exists():
            shutil.rmtree(directory)
            print(f"Removed {directory}")
    
    # Create dist directory
    DIST_DIR.mkdir(exist_ok=True)

def build_frontend():
    """Build the frontend React application."""
    print("Building frontend...")
    
    # Install dependencies
    run_command("npm install", cwd=FRONTEND_DIR)
    
    # Build production version
    run_command("npm run build", cwd=FRONTEND_DIR)
    
    # Copy built files to backend static directory
    frontend_dist = FRONTEND_DIR / "dist"
    backend_static = BACKEND_DIR / "app" / "static"
    
    if backend_static.exists():
        shutil.rmtree(backend_static)
    
    shutil.copytree(frontend_dist, backend_static)
    print(f"Frontend built and copied to {backend_static}")

def install_backend_dependencies():
    """Install backend Python dependencies."""
    print("Installing backend dependencies...")
    
    # Install requirements
    run_command(f"{sys.executable} -m pip install -r requirements.txt", cwd=PROJECT_ROOT)
    run_command(f"{sys.executable} -m pip install pyinstaller", cwd=PROJECT_ROOT)

def create_pyinstaller_spec():
    """Create PyInstaller spec file."""
    print("Creating PyInstaller spec file...")
    
    spec_content = '''# -*- mode: python ; coding: utf-8 -*-

import sys
from pathlib import Path

# Project paths
project_root = Path(SPECPATH).parent
backend_dir = project_root / "backend"
frontend_static = backend_dir / "app" / "static"

block_cipher = None

# Data files to include
datas = []

# Include frontend static files
if frontend_static.exists():
    datas.append((str(frontend_static), 'app/static'))

# Include backend templates and other data
datas.extend([
    (str(backend_dir / "app" / "templates"), 'app/templates'),
    (str(project_root / "data"), 'data'),
])

# Hidden imports for dependencies
hiddenimports = [
    'uvicorn',
    'fastapi',
    'sqlalchemy',
    'pydantic',
    'arxiv',
    'Bio',
    'googletrans',
    'PyMuPDF',
    'pdfplumber',
    'aiohttp',
    'cryptography',
    'passlib',
    'python-multipart',
    'jinja2',
    'starlette',
    'uvloop',
    'httptools',
    'websockets',
    'email_validator',
    'orjson',
    'ujson',
]

a = Analysis(
    ['main.py'],
    pathex=[str(project_root)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='AcademicPaperManager',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)
'''
    
    spec_file = PROJECT_ROOT / "AcademicPaperManager.spec"
    with open(spec_file, 'w', encoding='utf-8') as f:
        f.write(spec_content)
    
    print(f"Created spec file: {spec_file}")
    return spec_file

def build_executable(spec_file):
    """Build executable using PyInstaller."""
    print("Building executable with PyInstaller...")
    
    # Run PyInstaller
    run_command(f"pyinstaller --clean {spec_file}", cwd=PROJECT_ROOT)
    
    # Get the platform-specific executable name
    system = platform.system().lower()
    arch = platform.machine().lower()
    
    if system == "windows":
        exe_name = "AcademicPaperManager.exe"
        platform_name = f"windows-{arch}"
    elif system == "darwin":
        exe_name = "AcademicPaperManager"
        platform_name = f"macos-{arch}"
    else:
        exe_name = "AcademicPaperManager"
        platform_name = f"linux-{arch}"
    
    # Copy executable to dist directory with platform-specific name
    source_exe = PROJECT_ROOT / "dist" / exe_name
    target_exe = DIST_DIR / f"AcademicPaperManager-{platform_name}{'.exe' if system == 'windows' else ''}"
    
    if source_exe.exists():
        shutil.copy2(source_exe, target_exe)
        print(f"Executable created: {target_exe}")
        
        # Make executable on Unix systems
        if system != "windows":
            os.chmod(target_exe, 0o755)
        
        return target_exe
    else:
        raise FileNotFoundError(f"Executable not found: {source_exe}")

def create_portable_package(executable_path):
    """Create a portable package with the executable and necessary files."""
    print("Creating portable package...")
    
    system = platform.system().lower()
    arch = platform.machine().lower()
    platform_name = f"{system}-{arch}"
    
    package_dir = DIST_DIR / f"AcademicPaperManager-{platform_name}"
    package_dir.mkdir(exist_ok=True)
    
    # Copy executable
    shutil.copy2(executable_path, package_dir)
    
    # Create data directory structure
    data_dir = package_dir / "data"
    data_dir.mkdir(exist_ok=True)
    
    # Create subdirectories
    (data_dir / "papers").mkdir(exist_ok=True)
    (data_dir / "translation_cache").mkdir(exist_ok=True)
    
    # Copy README and other documentation
    readme_content = f"""# Academic Paper Manager

## Installation

This is a portable version of Academic Paper Manager. No installation is required.

## Usage

1. Extract this package to any directory
2. Run the executable:
   - Windows: Double-click `AcademicPaperManager.exe`
   - macOS/Linux: Run `./AcademicPaperManager` in terminal

## First Run

On first run, the application will:
1. Create necessary data directories
2. Initialize the database
3. Open your default web browser to http://localhost:8000

## Data Storage

All application data is stored in the `data/` directory:
- `data/database.db` - Application database
- `data/papers/` - Downloaded PDF files
- `data/translation_cache/` - Translation cache

## Requirements

- LM Studio (for Q&A functionality)
- Internet connection (for paper search and translation)

## Uninstallation

Simply delete this directory. No system files are modified.

## Version

Built on: {platform.platform()}
Python version: {sys.version}
"""
    
    with open(package_dir / "README.txt", 'w', encoding='utf-8') as f:
        f.write(readme_content)
    
    # Create startup script for Unix systems
    if system != "windows":
        startup_script = package_dir / "start.sh"
        script_content = f"""#!/bin/bash
# Academic Paper Manager Startup Script

# Get the directory where this script is located
DIR="$( cd "$( dirname "${{BASH_SOURCE[0]}}" )" &> /dev/null && pwd )"

# Change to the application directory
cd "$DIR"

# Run the application
./AcademicPaperManager "$@"
"""
        with open(startup_script, 'w', encoding='utf-8') as f:
            f.write(script_content)
        os.chmod(startup_script, 0o755)
    
    # Create archive
    archive_name = f"AcademicPaperManager-{platform_name}"
    if system == "windows":
        archive_path = shutil.make_archive(
            str(DIST_DIR / archive_name), 
            'zip', 
            str(package_dir)
        )
    else:
        archive_path = shutil.make_archive(
            str(DIST_DIR / archive_name), 
            'gztar', 
            str(package_dir)
        )
    
    print(f"Portable package created: {archive_path}")
    return archive_path

def create_installer_script():
    """Create installer script for easy setup."""
    print("Creating installer script...")
    
    system = platform.system().lower()
    
    if system == "windows":
        installer_content = '''@echo off
echo Academic Paper Manager Installer
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo Python is not installed or not in PATH.
    echo Please install Python 3.9 or later from https://python.org
    pause
    exit /b 1
)

REM Check Python version
for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i
echo Found Python %PYTHON_VERSION%

REM Install dependencies
echo Installing dependencies...
pip install -r requirements.txt

REM Build application
echo Building application...
python scripts/build.py

echo.
echo Build complete! Check the dist/ directory for the executable.
pause
'''
        installer_path = PROJECT_ROOT / "install.bat"
    else:
        installer_content = '''#!/bin/bash
echo "Academic Paper Manager Installer"
echo

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "Python 3 is not installed. Please install Python 3.9 or later."
    exit 1
fi

# Check Python version
PYTHON_VERSION=$(python3 --version 2>&1 | cut -d' ' -f2)
echo "Found Python $PYTHON_VERSION"

# Install dependencies
echo "Installing dependencies..."
pip3 install -r requirements.txt

# Build application
echo "Building application..."
python3 scripts/build.py

echo
echo "Build complete! Check the dist/ directory for the executable."
'''
        installer_path = PROJECT_ROOT / "install.sh"
        
    with open(installer_path, 'w', encoding='utf-8') as f:
        f.write(installer_content)
    
    if system != "windows":
        os.chmod(installer_path, 0o755)
    
    print(f"Installer script created: {installer_path}")

def main():
    """Main build process."""
    print("Academic Paper Manager Build Script")
    print("=" * 50)
    
    try:
        # Clean previous builds
        clean_build_directories()
        
        # Build frontend
        build_frontend()
        
        # Install backend dependencies
        install_backend_dependencies()
        
        # Create PyInstaller spec
        spec_file = create_pyinstaller_spec()
        
        # Build executable
        executable_path = build_executable(spec_file)
        
        # Create portable package
        package_path = create_portable_package(executable_path)
        
        # Create installer script
        create_installer_script()
        
        print("\n" + "=" * 50)
        print("Build completed successfully!")
        print(f"Executable: {executable_path}")
        print(f"Package: {package_path}")
        print("=" * 50)
        
    except Exception as e:
        print(f"\nBuild failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()