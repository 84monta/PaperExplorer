#!/usr/bin/env python3
"""
Cross-platform build script for Academic Paper Manager
Builds executables for Windows, macOS, and Linux using GitHub Actions or Docker
"""

import os
import sys
import json
import subprocess
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent

def create_github_workflow():
    """Create GitHub Actions workflow for cross-platform builds."""
    print("Creating GitHub Actions workflow...")
    
    workflow_content = '''name: Build Cross-Platform Executables

on:
  push:
    tags:
      - 'v*'
  workflow_dispatch:

jobs:
  build:
    runs-on: ${{ matrix.os }}
    strategy:
      matrix:
        include:
          - os: windows-latest
            platform: windows
            arch: x64
          - os: macos-latest
            platform: macos
            arch: x64
          - os: ubuntu-latest
            platform: linux
            arch: x64

    steps:
    - uses: actions/checkout@v4

    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'

    - name: Set up Node.js
      uses: actions/setup-node@v4
      with:
        node-version: '18'

    - name: Install Python dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -r requirements.txt
        pip install pyinstaller

    - name: Build frontend
      run: |
        cd frontend
        npm install
        npm run build

    - name: Copy frontend to backend
      shell: bash
      run: |
        mkdir -p backend/app/static
        cp -r frontend/dist/* backend/app/static/

    - name: Build executable
      run: python scripts/build.py

    - name: Upload artifacts
      uses: actions/upload-artifact@v4
      with:
        name: AcademicPaperManager-${{ matrix.platform }}-${{ matrix.arch }}
        path: dist/AcademicPaperManager-*

  release:
    needs: build
    runs-on: ubuntu-latest
    if: startsWith(github.ref, 'refs/tags/')
    
    steps:
    - uses: actions/checkout@v4
    
    - name: Download all artifacts
      uses: actions/download-artifact@v4
      with:
        path: artifacts

    - name: Create Release
      uses: softprops/action-gh-release@v1
      with:
        files: artifacts/**/*
        draft: false
        prerelease: false
      env:
        GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
'''
    
    workflow_dir = PROJECT_ROOT / ".github" / "workflows"
    workflow_dir.mkdir(parents=True, exist_ok=True)
    
    workflow_file = workflow_dir / "build.yml"
    with open(workflow_file, 'w', encoding='utf-8') as f:
        f.write(workflow_content)
    
    print(f"GitHub workflow created: {workflow_file}")

def create_docker_build():
    """Create Docker-based build system."""
    print("Creating Docker build configuration...")
    
    # Dockerfile for Linux builds
    dockerfile_content = '''FROM python:3.11-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \\
    curl \\
    build-essential \\
    && rm -rf /var/lib/apt/lists/*

# Install Node.js
RUN curl -fsSL https://deb.nodesource.com/setup_18.x | bash - \\
    && apt-get install -y nodejs

# Set working directory
WORKDIR /app

# Copy project files
COPY . .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install --no-cache-dir pyinstaller

# Build application
RUN python scripts/build.py

# Create output directory
RUN mkdir -p /output
RUN cp dist/* /output/

VOLUME ["/output"]
CMD ["cp", "-r", "/app/dist/*", "/output/"]
'''
    
    dockerfile_path = PROJECT_ROOT / "Dockerfile.build"
    with open(dockerfile_path, 'w', encoding='utf-8') as f:
        f.write(dockerfile_content)
    
    # Docker Compose for multi-platform builds
    compose_content = '''version: '3.8'

services:
  build-linux:
    build:
      context: .
      dockerfile: Dockerfile.build
    volumes:
      - ./dist:/output
    platform: linux/amd64

  build-linux-arm:
    build:
      context: .
      dockerfile: Dockerfile.build
    volumes:
      - ./dist:/output
    platform: linux/arm64
'''
    
    compose_path = PROJECT_ROOT / "docker-compose.build.yml"
    with open(compose_path, 'w', encoding='utf-8') as f:
        f.write(compose_content)
    
    print(f"Docker build files created: {dockerfile_path}, {compose_path}")

def create_build_scripts():
    """Create platform-specific build scripts."""
    print("Creating platform-specific build scripts...")
    
    # Windows build script
    windows_script = '''@echo off
setlocal enabledelayedexpansion

echo Building Academic Paper Manager for Windows...
echo.

REM Check requirements
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python not found. Please install Python 3.9+
    exit /b 1
)

node --version >nul 2>&1
if errorlevel 1 (
    echo Error: Node.js not found. Please install Node.js 18+
    exit /b 1
)

REM Clean previous builds
if exist dist rmdir /s /q dist
if exist build rmdir /s /q build

REM Install dependencies
echo Installing Python dependencies...
pip install -r requirements.txt
pip install pyinstaller

REM Build frontend
echo Building frontend...
cd frontend
call npm install
call npm run build
cd ..

REM Copy frontend to backend
echo Copying frontend files...
if exist backend\\app\\static rmdir /s /q backend\\app\\static
xcopy /e /i frontend\\dist backend\\app\\static

REM Build executable
echo Building executable...
python scripts\\build.py

echo.
echo Build completed! Check the dist\\ directory.
pause
'''
    
    windows_script_path = PROJECT_ROOT / "build_windows.bat"
    with open(windows_script_path, 'w', encoding='utf-8') as f:
        f.write(windows_script)
    
    # Unix build script
    unix_script = '''#!/bin/bash
set -e

echo "Building Academic Paper Manager for $(uname -s)..."
echo

# Check requirements
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 not found. Please install Python 3.9+"
    exit 1
fi

if ! command -v node &> /dev/null; then
    echo "Error: Node.js not found. Please install Node.js 18+"
    exit 1
fi

# Clean previous builds
rm -rf dist build

# Install dependencies
echo "Installing Python dependencies..."
pip3 install -r requirements.txt
pip3 install pyinstaller

# Build frontend
echo "Building frontend..."
cd frontend
npm install
npm run build
cd ..

# Copy frontend to backend
echo "Copying frontend files..."
rm -rf backend/app/static
cp -r frontend/dist backend/app/static

# Build executable
echo "Building executable..."
python3 scripts/build.py

echo
echo "Build completed! Check the dist/ directory."
'''
    
    unix_script_path = PROJECT_ROOT / "build_unix.sh"
    with open(unix_script_path, 'w', encoding='utf-8') as f:
        f.write(unix_script)
    os.chmod(unix_script_path, 0o755)
    
    print(f"Build scripts created: {windows_script_path}, {unix_script_path}")

def create_release_script():
    """Create release preparation script."""
    print("Creating release script...")
    
    release_script = '''#!/usr/bin/env python3
"""
Release preparation script for Academic Paper Manager
"""

import os
import sys
import json
import subprocess
import hashlib
from pathlib import Path
from datetime import datetime

PROJECT_ROOT = Path(__file__).parent.parent

def get_version():
    """Get version from package.json or setup.py."""
    package_json = PROJECT_ROOT / "package.json"
    if package_json.exists():
        with open(package_json) as f:
            data = json.load(f)
            return data.get("version", "0.1.0")
    return "0.1.0"

def calculate_checksums():
    """Calculate checksums for all files in dist directory."""
    dist_dir = PROJECT_ROOT / "dist"
    checksums = {}
    
    for file_path in dist_dir.glob("*"):
        if file_path.is_file():
            with open(file_path, "rb") as f:
                content = f.read()
                sha256_hash = hashlib.sha256(content).hexdigest()
                checksums[file_path.name] = {
                    "sha256": sha256_hash,
                    "size": len(content)
                }
    
    return checksums

def create_release_notes():
    """Create release notes template."""
    version = get_version()
    date = datetime.now().strftime("%Y-%m-%d")
    
    notes = f"""# Academic Paper Manager v{version}

Released: {date}

## Features

- Search and download papers from ArXiv and PubMed
- Local LLM integration for Q&A functionality
- Automatic translation of abstracts
- Cross-platform desktop application
- Portable installation (no system dependencies)

## Installation

### Windows
1. Download `AcademicPaperManager-windows-*.zip`
2. Extract to any directory
3. Run `AcademicPaperManager.exe`

### macOS
1. Download `AcademicPaperManager-macos-*.tar.gz`
2. Extract: `tar -xzf AcademicPaperManager-macos-*.tar.gz`
3. Run: `./AcademicPaperManager`

### Linux
1. Download `AcademicPaperManager-linux-*.tar.gz`
2. Extract: `tar -xzf AcademicPaperManager-linux-*.tar.gz`
3. Run: `./AcademicPaperManager`

## Requirements

- LM Studio (for Q&A functionality)
- Internet connection (for paper search and translation)

## Changes

- Initial release

## Known Issues

- None

## Checksums

"""
    
    checksums = calculate_checksums()
    for filename, data in checksums.items():
        notes += f"- `{filename}`: {data['sha256']} ({data['size']} bytes)\\n"
    
    return notes

def main():
    version = get_version()
    print(f"Preparing release for version {version}")
    
    # Create release notes
    notes = create_release_notes()
    notes_file = PROJECT_ROOT / f"RELEASE_NOTES_v{version}.md"
    with open(notes_file, "w") as f:
        f.write(notes)
    
    print(f"Release notes created: {notes_file}")
    
    # Create checksums file
    checksums = calculate_checksums()
    checksums_file = PROJECT_ROOT / "dist" / "checksums.json"
    with open(checksums_file, "w") as f:
        json.dump(checksums, f, indent=2)
    
    print(f"Checksums file created: {checksums_file}")
    print("Release preparation complete!")

if __name__ == "__main__":
    main()
'''
    
    release_script_path = PROJECT_ROOT / "scripts" / "prepare_release.py"
    with open(release_script_path, 'w', encoding='utf-8') as f:
        f.write(release_script)
    
    print(f"Release script created: {release_script_path}")

def main():
    """Main function to create all build configurations."""
    print("Creating cross-platform build configuration...")
    print("=" * 50)
    
    create_github_workflow()
    create_docker_build()
    create_build_scripts()
    create_release_script()
    
    print("\n" + "=" * 50)
    print("Cross-platform build configuration created!")
    print("\nNext steps:")
    print("1. Commit and push to GitHub to trigger automated builds")
    print("2. Or run platform-specific build scripts locally:")
    print("   - Windows: build_windows.bat")
    print("   - Unix: ./build_unix.sh")
    print("3. Use Docker for Linux builds: docker-compose -f docker-compose.build.yml up")
    print("=" * 50)

if __name__ == "__main__":
    main()