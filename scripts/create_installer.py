#!/usr/bin/env python3
"""
Installer creation script for Academic Paper Manager
Creates platform-specific installers and portable packages
"""

import os
import sys
import shutil
import platform
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
DIST_DIR = PROJECT_ROOT / "dist"

def create_windows_installer():
    """Create Windows installer using NSIS or Inno Setup."""
    print("Creating Windows installer...")
    
    # NSIS installer script
    nsis_script = '''!define APPNAME "Academic Paper Manager"
!define COMPANYNAME "Academic Paper Manager"
!define DESCRIPTION "Academic paper search, download, and analysis tool"
!define VERSIONMAJOR 1
!define VERSIONMINOR 0
!define VERSIONBUILD 0

!define HELPURL "https://github.com/your-repo/academic-paper-manager"
!define UPDATEURL "https://github.com/your-repo/academic-paper-manager/releases"
!define ABOUTURL "https://github.com/your-repo/academic-paper-manager"

!define INSTALLSIZE 100000  # Size in KB

RequestExecutionLevel admin
InstallDir "$PROGRAMFILES\\${APPNAME}"
Name "${APPNAME}"
Icon "icon.ico"
outFile "AcademicPaperManagerInstaller.exe"

!include LogicLib.nsh

page components
page directory
page instfiles

!macro VerifyUserIsAdmin
UserInfo::GetAccountType
pop $0
${If} $0 != "admin"
    messageBox mb_iconstop "Administrator rights required!"
    setErrorLevel 740
    quit
${EndIf}
!macroend

function .onInit
    setShellVarContext all
    !insertmacro VerifyUserIsAdmin
functionEnd

section "install"
    setOutPath $INSTDIR
    
    # Copy application files
    file /r "dist\\AcademicPaperManager.exe"
    file /r "data"
    file "README.txt"
    
    # Create uninstaller
    writeUninstaller "$INSTDIR\\uninstall.exe"
    
    # Create start menu shortcuts
    createDirectory "$SMPROGRAMS\\${APPNAME}"
    createShortCut "$SMPROGRAMS\\${APPNAME}\\${APPNAME}.lnk" "$INSTDIR\\AcademicPaperManager.exe"
    createShortCut "$SMPROGRAMS\\${APPNAME}\\Uninstall.lnk" "$INSTDIR\\uninstall.exe"
    
    # Create desktop shortcut
    createShortCut "$DESKTOP\\${APPNAME}.lnk" "$INSTDIR\\AcademicPaperManager.exe"
    
    # Registry information for add/remove programs
    WriteRegStr HKLM "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\${APPNAME}" "DisplayName" "${APPNAME}"
    WriteRegStr HKLM "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\${APPNAME}" "UninstallString" "$INSTDIR\\uninstall.exe"
    WriteRegStr HKLM "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\${APPNAME}" "InstallLocation" "$INSTDIR"
    WriteRegStr HKLM "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\${APPNAME}" "DisplayIcon" "$INSTDIR\\AcademicPaperManager.exe"
    WriteRegStr HKLM "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\${APPNAME}" "Publisher" "${COMPANYNAME}"
    WriteRegStr HKLM "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\${APPNAME}" "HelpLink" "${HELPURL}"
    WriteRegStr HKLM "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\${APPNAME}" "URLUpdateInfo" "${UPDATEURL}"
    WriteRegStr HKLM "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\${APPNAME}" "URLInfoAbout" "${ABOUTURL}"
    WriteRegStr HKLM "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\${APPNAME}" "DisplayVersion" "${VERSIONMAJOR}.${VERSIONMINOR}.${VERSIONBUILD}"
    WriteRegDWORD HKLM "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\${APPNAME}" "VersionMajor" ${VERSIONMAJOR}
    WriteRegDWORD HKLM "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\${APPNAME}" "VersionMinor" ${VERSIONMINOR}
    WriteRegDWORD HKLM "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\${APPNAME}" "NoModify" 1
    WriteRegDWORD HKLM "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\${APPNAME}" "NoRepair" 1
    WriteRegDWORD HKLM "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\${APPNAME}" "EstimatedSize" ${INSTALLSIZE}
sectionEnd

section "uninstall"
    # Remove files
    delete "$INSTDIR\\AcademicPaperManager.exe"
    delete "$INSTDIR\\README.txt"
    delete "$INSTDIR\\uninstall.exe"
    rmDir /r "$INSTDIR\\data"
    rmDir "$INSTDIR"
    
    # Remove shortcuts
    delete "$SMPROGRAMS\\${APPNAME}\\${APPNAME}.lnk"
    delete "$SMPROGRAMS\\${APPNAME}\\Uninstall.lnk"
    rmDir "$SMPROGRAMS\\${APPNAME}"
    delete "$DESKTOP\\${APPNAME}.lnk"
    
    # Remove registry entries
    DeleteRegKey HKLM "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\${APPNAME}"
sectionEnd
'''
    
    nsis_file = DIST_DIR / "installer.nsi"
    with open(nsis_file, 'w', encoding='utf-8') as f:
        f.write(nsis_script)
    
    print(f"NSIS installer script created: {nsis_file}")
    print("To build installer, install NSIS and run: makensis installer.nsi")

def create_macos_installer():
    """Create macOS installer package."""
    print("Creating macOS installer...")
    
    # Create app bundle structure
    app_name = "Academic Paper Manager.app"
    app_dir = DIST_DIR / app_name
    contents_dir = app_dir / "Contents"
    macos_dir = contents_dir / "MacOS"
    resources_dir = contents_dir / "Resources"
    
    # Create directories
    macos_dir.mkdir(parents=True, exist_ok=True)
    resources_dir.mkdir(parents=True, exist_ok=True)
    
    # Info.plist
    info_plist = '''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleExecutable</key>
    <string>AcademicPaperManager</string>
    <key>CFBundleIdentifier</key>
    <string>com.academicpapermanager.app</string>
    <key>CFBundleName</key>
    <string>Academic Paper Manager</string>
    <key>CFBundleVersion</key>
    <string>1.0.0</string>
    <key>CFBundleShortVersionString</key>
    <string>1.0</string>
    <key>CFBundleInfoDictionaryVersion</key>
    <string>6.0</string>
    <key>CFBundlePackageType</key>
    <string>APPL</string>
    <key>CFBundleSignature</key>
    <string>????</string>
    <key>LSMinimumSystemVersion</key>
    <string>10.15</string>
    <key>NSHighResolutionCapable</key>
    <true/>
    <key>NSAppTransportSecurity</key>
    <dict>
        <key>NSAllowsArbitraryLoads</key>
        <true/>
    </dict>
</dict>
</plist>
'''
    
    with open(contents_dir / "Info.plist", 'w') as f:
        f.write(info_plist)
    
    # Copy executable
    exe_source = DIST_DIR / "AcademicPaperManager"
    if exe_source.exists():
        shutil.copy2(exe_source, macos_dir / "AcademicPaperManager")
        os.chmod(macos_dir / "AcademicPaperManager", 0o755)
    
    # Create DMG creation script
    dmg_script = f'''#!/bin/bash
# Create DMG for Academic Paper Manager

APP_NAME="Academic Paper Manager"
DMG_NAME="AcademicPaperManager-macOS"
SOURCE_DIR="{app_dir}"
DMG_DIR="dmg_temp"

# Clean up
rm -rf "$DMG_DIR"
rm -f "$DMG_NAME.dmg"

# Create temporary DMG directory
mkdir "$DMG_DIR"
cp -R "$SOURCE_DIR" "$DMG_DIR/"

# Create Applications symlink
ln -s /Applications "$DMG_DIR/Applications"

# Create DMG
hdiutil create -volname "$APP_NAME" -srcfolder "$DMG_DIR" -ov -format UDZO "$DMG_NAME.dmg"

# Clean up
rm -rf "$DMG_DIR"

echo "DMG created: $DMG_NAME.dmg"
'''
    
    dmg_script_path = DIST_DIR / "create_dmg.sh"
    with open(dmg_script_path, 'w') as f:
        f.write(dmg_script)
    os.chmod(dmg_script_path, 0o755)
    
    print(f"macOS app bundle created: {app_dir}")
    print(f"DMG creation script: {dmg_script_path}")

def create_linux_installer():
    """Create Linux installer packages."""
    print("Creating Linux installer...")
    
    # Create .deb package structure
    deb_dir = DIST_DIR / "academic-paper-manager_1.0.0_amd64"
    debian_dir = deb_dir / "DEBIAN"
    usr_bin_dir = deb_dir / "usr" / "bin"
    usr_share_dir = deb_dir / "usr" / "share" / "academic-paper-manager"
    applications_dir = deb_dir / "usr" / "share" / "applications"
    
    # Create directories
    debian_dir.mkdir(parents=True, exist_ok=True)
    usr_bin_dir.mkdir(parents=True, exist_ok=True)
    usr_share_dir.mkdir(parents=True, exist_ok=True)
    applications_dir.mkdir(parents=True, exist_ok=True)
    
    # Control file
    control_content = '''Package: academic-paper-manager
Version: 1.0.0
Section: science
Priority: optional
Architecture: amd64
Depends: python3 (>= 3.9), python3-pip
Maintainer: Academic Paper Manager Team <team@example.com>
Description: Academic paper search, download, and analysis tool
 Academic Paper Manager is a desktop application for searching,
 downloading, and analyzing academic papers from ArXiv and PubMed.
 It includes LLM integration for Q&A functionality and automatic
 translation capabilities.
'''
    
    with open(debian_dir / "control", 'w') as f:
        f.write(control_content)
    
    # Desktop entry
    desktop_entry = '''[Desktop Entry]
Version=1.0
Type=Application
Name=Academic Paper Manager
Comment=Academic paper search and analysis tool
Exec=/usr/bin/academic-paper-manager
Icon=academic-paper-manager
Terminal=false
Categories=Science;Education;
'''
    
    with open(applications_dir / "academic-paper-manager.desktop", 'w') as f:
        f.write(desktop_entry)
    
    # Launcher script
    launcher_script = '''#!/bin/bash
# Academic Paper Manager Launcher

# Set up environment
export ACADEMIC_PAPER_MANAGER_DATA_DIR="$HOME/.local/share/academic-paper-manager"

# Create data directory if it doesn't exist
mkdir -p "$ACADEMIC_PAPER_MANAGER_DATA_DIR"

# Run the application
exec /usr/share/academic-paper-manager/AcademicPaperManager "$@"
'''
    
    with open(usr_bin_dir / "academic-paper-manager", 'w') as f:
        f.write(launcher_script)
    os.chmod(usr_bin_dir / "academic-paper-manager", 0o755)
    
    # Copy executable
    exe_source = DIST_DIR / "AcademicPaperManager"
    if exe_source.exists():
        shutil.copy2(exe_source, usr_share_dir / "AcademicPaperManager")
        os.chmod(usr_share_dir / "AcademicPaperManager", 0o755)
    
    # Create .deb package script
    deb_script = f'''#!/bin/bash
# Build .deb package

cd "{DIST_DIR}"
dpkg-deb --build academic-paper-manager_1.0.0_amd64
echo "Debian package created: academic-paper-manager_1.0.0_amd64.deb"
'''
    
    deb_script_path = DIST_DIR / "build_deb.sh"
    with open(deb_script_path, 'w') as f:
        f.write(deb_script)
    os.chmod(deb_script_path, 0o755)
    
    # Create AppImage script
    appimage_script = '''#!/bin/bash
# Create AppImage for Academic Paper Manager

APP_NAME="Academic_Paper_Manager"
APP_DIR="$APP_NAME.AppDir"

# Clean up
rm -rf "$APP_DIR"
rm -f "$APP_NAME-x86_64.AppImage"

# Create AppDir structure
mkdir -p "$APP_DIR/usr/bin"
mkdir -p "$APP_DIR/usr/share/applications"
mkdir -p "$APP_DIR/usr/share/icons/hicolor/256x256/apps"

# Copy executable
cp AcademicPaperManager "$APP_DIR/usr/bin/"

# Create desktop file
cat > "$APP_DIR/academic-paper-manager.desktop" << EOF
[Desktop Entry]
Type=Application
Name=Academic Paper Manager
Exec=AcademicPaperManager
Icon=academic-paper-manager
Categories=Science;Education;
EOF

# Copy desktop file to applications
cp "$APP_DIR/academic-paper-manager.desktop" "$APP_DIR/usr/share/applications/"

# Create AppRun
cat > "$APP_DIR/AppRun" << 'EOF'
#!/bin/bash
HERE="$(dirname "$(readlink -f "${0}")")"
export PATH="${HERE}/usr/bin:${PATH}"
exec "${HERE}/usr/bin/AcademicPaperManager" "$@"
EOF
chmod +x "$APP_DIR/AppRun"

# Download appimagetool if not present
if [ ! -f "appimagetool-x86_64.AppImage" ]; then
    wget https://github.com/AppImage/AppImageKit/releases/download/continuous/appimagetool-x86_64.AppImage
    chmod +x appimagetool-x86_64.AppImage
fi

# Build AppImage
./appimagetool-x86_64.AppImage "$APP_DIR" "$APP_NAME-x86_64.AppImage"

echo "AppImage created: $APP_NAME-x86_64.AppImage"
'''
    
    appimage_script_path = DIST_DIR / "build_appimage.sh"
    with open(appimage_script_path, 'w') as f:
        f.write(appimage_script)
    os.chmod(appimage_script_path, 0o755)
    
    print(f"Debian package structure created: {deb_dir}")
    print(f"Build scripts created: {deb_script_path}, {appimage_script_path}")

def create_portable_launcher():
    """Create portable launcher scripts."""
    print("Creating portable launcher scripts...")
    
    # Windows portable launcher
    windows_launcher = '''@echo off
setlocal

REM Get the directory where this script is located
set "APP_DIR=%~dp0"
set "DATA_DIR=%APP_DIR%data"

REM Create data directory if it doesn't exist
if not exist "%DATA_DIR%" mkdir "%DATA_DIR%"

REM Set environment variables
set "ACADEMIC_PAPER_MANAGER_DATA_DIR=%DATA_DIR%"
set "ACADEMIC_PAPER_MANAGER_PORTABLE=1"

REM Run the application
"%APP_DIR%AcademicPaperManager.exe" %*
'''
    
    windows_launcher_path = DIST_DIR / "launch_portable.bat"
    with open(windows_launcher_path, 'w') as f:
        f.write(windows_launcher)
    
    # Unix portable launcher
    unix_launcher = '''#!/bin/bash
# Portable launcher for Academic Paper Manager

# Get the directory where this script is located
APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DATA_DIR="$APP_DIR/data"

# Create data directory if it doesn't exist
mkdir -p "$DATA_DIR"

# Set environment variables
export ACADEMIC_PAPER_MANAGER_DATA_DIR="$DATA_DIR"
export ACADEMIC_PAPER_MANAGER_PORTABLE=1

# Run the application
exec "$APP_DIR/AcademicPaperManager" "$@"
'''
    
    unix_launcher_path = DIST_DIR / "launch_portable.sh"
    with open(unix_launcher_path, 'w') as f:
        f.write(unix_launcher)
    os.chmod(unix_launcher_path, 0o755)
    
    print(f"Portable launchers created: {windows_launcher_path}, {unix_launcher_path}")

def main():
    """Main function to create installers for all platforms."""
    print("Creating installers for Academic Paper Manager")
    print("=" * 50)
    
    # Ensure dist directory exists
    DIST_DIR.mkdir(exist_ok=True)
    
    system = platform.system().lower()
    
    if system == "windows":
        create_windows_installer()
    elif system == "darwin":
        create_macos_installer()
    else:
        create_linux_installer()
    
    # Always create portable launcher
    create_portable_launcher()
    
    print("\n" + "=" * 50)
    print("Installer creation completed!")
    print(f"Platform: {system}")
    print("Check the dist/ directory for installer files and scripts.")
    print("=" * 50)

if __name__ == "__main__":
    main()