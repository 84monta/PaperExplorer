#!/usr/bin/env python3
"""
Setup script for Academic Paper Manager
"""

import os
import sys
import subprocess
from pathlib import Path


def run_command(command: list[str], cwd: Path = None) -> bool:
    """Run a command and return success status"""
    try:
        result = subprocess.run(
            command,
            cwd=cwd,
            check=True,
            capture_output=True,
            text=True
        )
        print(f"✓ {' '.join(command)}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ {' '.join(command)}: {e}")
        if e.stdout:
            print(f"stdout: {e.stdout}")
        if e.stderr:
            print(f"stderr: {e.stderr}")
        return False
    except FileNotFoundError:
        print(f"✗ Command not found: {command[0]}")
        return False


def setup_python_environment():
    """Setup Python virtual environment and dependencies"""
    print("🐍 Python環境をセットアップ中...")
    
    # Check Python version
    if sys.version_info < (3, 9):
        print("✗ Python 3.9以上が必要です")
        return False
    
    print(f"✓ Python {sys.version}")
    
    # Install Python dependencies
    if not run_command([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"]):
        return False
    
    return True


def setup_frontend():
    """Setup frontend dependencies"""
    print("⚛️ フロントエンド環境をセットアップ中...")
    
    frontend_dir = Path("frontend")
    
    if not frontend_dir.exists():
        print("✗ frontendディレクトリが見つかりません")
        return False
    
    # Check Node.js
    if not run_command(["node", "--version"]):
        print("✗ Node.jsが見つかりません。https://nodejs.org/ からインストールしてください")
        return False
    
    # Try different npm commands (npm might be in different locations)
    npm_commands = ["npm", "npm.cmd", "npm.exe"]
    npm_found = False
    
    for npm_cmd in npm_commands:
        try:
            if run_command([npm_cmd, "--version"]):
                print(f"✓ Found npm: {npm_cmd}")
                # Install npm dependencies
                if run_command([npm_cmd, "install"], cwd=frontend_dir):
                    npm_found = True
                    break
        except:
            continue
    
    if not npm_found:
        print("✗ npmが見つかりません。Node.jsを再インストールするか、パスを確認してください")
        print("  代替案: フロントエンドビルドをスキップして続行します")
        return True  # Continue without frontend for now
    
    return True


def create_initial_config():
    """Create initial configuration files"""
    print("⚙️ 初期設定ファイルを作成中...")
    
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
        print("✓ .env ファイルを作成しました")
    
    # Create data directories
    data_dirs = [
        Path("data"),
        Path("data/papers"),
        Path("data/config")
    ]
    
    for directory in data_dirs:
        directory.mkdir(parents=True, exist_ok=True)
        print(f"✓ ディレクトリを作成: {directory}")
    
    return True


def main():
    """Main setup function"""
    print("🚀 Academic Paper Manager セットアップ")
    print("=" * 50)
    
    success = True
    
    # Setup Python environment
    if not setup_python_environment():
        success = False
    
    # Setup frontend
    if not setup_frontend():
        success = False
    
    # Create initial configuration
    if not create_initial_config():
        success = False
    
    print("=" * 50)
    
    if success:
        print("✅ セットアップ完了!")
        print("\n次のコマンドでアプリケーションを起動できます:")
        print("  python main.py")
        print("\nまたは開発モードで起動:")
        print("  npm run dev")
    else:
        print("❌ セットアップに失敗しました")
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())