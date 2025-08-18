#!/usr/bin/env python3
"""
Academic Paper Manager - Main Entry Point
統合起動スクリプト：バックエンドとフロントエンドを統合して起動
"""

import os
import sys
import signal
import socket
import subprocess
import threading
import time
import webbrowser
import asyncio
import logging
from pathlib import Path
from typing import Optional
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class AcademicPaperManager:
    """Academic Paper Manager Application"""
    
    def __init__(self):
        self.backend_port = None
        self.frontend_port = None
        self.backend_process = None
        self.frontend_process = None
        self.server = None
        self.app_dir = Path(__file__).parent
        self.data_dir = self.app_dir / "data"
        self.frontend_dist = self.app_dir / "frontend" / "dist"
        self.running = False
        self.shutdown_event = threading.Event()
        self.startup_complete = threading.Event()
        
    def find_available_port(self, start_port: int = 8000, max_attempts: int = 100) -> int:
        """利用可能なポートを検出"""
        for port in range(start_port, start_port + max_attempts):
            try:
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                    s.bind(('127.0.0.1', port))
                    logger.info(f"利用可能なポートを検出: {port}")
                    return port
            except OSError as e:
                logger.debug(f"ポート {port} は使用中: {e}")
                continue
        raise RuntimeError(f"利用可能なポートが見つかりません (範囲: {start_port}-{start_port + max_attempts})")
    
    def setup_directories(self):
        """必要なディレクトリを作成"""
        directories = [
            self.data_dir,
            self.data_dir / "papers",
            self.data_dir / "translation_cache",
            self.data_dir / "config",
            self.data_dir / "logs"
        ]
        
        for directory in directories:
            try:
                directory.mkdir(parents=True, exist_ok=True)
                logger.info(f"ディレクトリを作成: {directory}")
            except Exception as e:
                logger.error(f"ディレクトリ作成エラー {directory}: {e}")
                raise
    
    def check_dependencies(self) -> bool:
        """依存関係をチェック"""
        try:
            # Python依存関係のチェック
            required_modules = ['fastapi', 'uvicorn', 'sqlalchemy', 'pydantic']
            for module in required_modules:
                try:
                    __import__(module)
                except ImportError as e:
                    logger.error(f"必要なモジュールが見つかりません: {module}")
                    logger.error("pip install -r requirements.txt を実行してください")
                    return False
            
            logger.info("Python依存関係: OK")
            
            # フロントエンドビルドファイルのチェック
            if self.frontend_dist.exists() and (self.frontend_dist / "index.html").exists():
                logger.info("フロントエンドビルド: OK")
                return True
            else:
                logger.warning("フロントエンドビルドが見つかりません")
                return self.build_frontend()
                
        except Exception as e:
            logger.error(f"依存関係チェックエラー: {e}")
            return False
    
    def build_frontend(self) -> bool:
        """フロントエンドをビルド"""
        frontend_dir = self.app_dir / "frontend"
        
        if not (frontend_dir / "package.json").exists():
            logger.error("フロントエンドソースが見つかりません")
            logger.info("開発モードでフロントエンドなしで起動します")
            return True  # フロントエンドなしでも動作させる
        
        try:
            logger.info("フロントエンドをビルド中...")
            
            # npm install
            result = subprocess.run(
                ["npm", "install"], 
                cwd=frontend_dir, 
                check=True,
                capture_output=True,
                text=True,
                timeout=300  # 5分のタイムアウト
            )
            logger.debug(f"npm install output: {result.stdout}")
            
            # npm run build
            result = subprocess.run(
                ["npm", "run", "build"], 
                cwd=frontend_dir, 
                check=True,
                capture_output=True,
                text=True,
                timeout=300  # 5分のタイムアウト
            )
            logger.debug(f"npm build output: {result.stdout}")
            
            logger.info("フロントエンドビルド完了")
            return True
            
        except subprocess.CalledProcessError as e:
            logger.error(f"フロントエンドビルドエラー: {e}")
            logger.error(f"stderr: {e.stderr}")
            logger.info("フロントエンドなしで起動します")
            return True  # ビルドに失敗してもバックエンドは起動
        except subprocess.TimeoutExpired:
            logger.error("フロントエンドビルドがタイムアウトしました")
            return True
        except FileNotFoundError:
            logger.error("npm が見つかりません。Node.jsをインストールしてください")
            logger.info("フロントエンドなしで起動します")
            return True
    
    def create_fastapi_app(self) -> FastAPI:
        """FastAPIアプリケーションを作成"""
        try:
            # バックエンドアプリをインポート
            from backend.app.main import app as backend_app
            app = backend_app
            logger.info("バックエンドアプリケーションを読み込みました")
        except ImportError as e:
            logger.warning(f"バックエンドアプリの読み込みに失敗: {e}")
            logger.info("基本的なFastAPIアプリを作成します")
            
            # 基本的なFastAPIアプリを作成
            app = FastAPI(
                title="Academic Paper Manager API",
                description="学術論文管理・分析API",
                version="1.0.0"
            )
            
            # CORS設定
            app.add_middleware(
                CORSMiddleware,
                allow_origins=["*"],
                allow_credentials=True,
                allow_methods=["*"],
                allow_headers=["*"],
            )
            
            @app.get("/api/health")
            async def health_check():
                return {
                    "status": "ok", 
                    "message": "Academic Paper Manager API (Minimal Mode)",
                    "port": self.backend_port
                }
        
        # 静的ファイル配信（フロントエンド）
        if self.frontend_dist.exists() and (self.frontend_dist / "index.html").exists():
            try:
                app.mount("/", StaticFiles(directory=str(self.frontend_dist), html=True), name="static")
                logger.info("フロントエンド静的ファイルを配信します")
            except Exception as e:
                logger.error(f"静的ファイル配信の設定に失敗: {e}")
        else:
            logger.warning("フロントエンドファイルが見つかりません - APIのみで起動")
        
        return app
    
    async def start_backend(self):
        """バックエンドサーバーを起動"""
        try:
            self.backend_port = self.find_available_port(8000)
            app = self.create_fastapi_app()
            
            # Uvicorn設定
            config = uvicorn.Config(
                app,
                host="127.0.0.1",
                port=self.backend_port,
                log_level="info",
                access_log=False,
                loop="asyncio"
            )
            
            self.server = uvicorn.Server(config)
            
            # サーバーを別スレッドで起動
            def run_server():
                asyncio.set_event_loop(asyncio.new_event_loop())
                asyncio.run(self.server.serve())
            
            self.backend_thread = threading.Thread(target=run_server, daemon=True)
            self.backend_thread.start()
            
            # サーバー起動を待機
            max_attempts = 50  # 5秒間待機
            for attempt in range(max_attempts):
                try:
                    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                        s.settimeout(1)
                        if s.connect_ex(('127.0.0.1', self.backend_port)) == 0:
                            logger.info(f"バックエンドサーバー起動: http://127.0.0.1:{self.backend_port}")
                            self.startup_complete.set()
                            return True
                    await asyncio.sleep(0.1)
                except Exception as e:
                    logger.debug(f"接続試行 {attempt + 1}/{max_attempts}: {e}")
            
            logger.error("バックエンドサーバーの起動に失敗しました")
            return False
            
        except Exception as e:
            logger.error(f"バックエンドサーバー起動エラー: {e}")
            return False
    
    def open_browser(self):
        """デフォルトブラウザでアプリを開く"""
        if not self.backend_port:
            logger.error("バックエンドポートが設定されていません")
            return
            
        url = f"http://127.0.0.1:{self.backend_port}"
        try:
            # サーバーが応答するまで少し待機
            time.sleep(1)
            webbrowser.open(url)
            logger.info(f"ブラウザでアプリを開きました: {url}")
        except Exception as e:
            logger.warning(f"ブラウザを自動で開けませんでした: {e}")
            logger.info(f"手動でアクセスしてください: {url}")
    
    def setup_signal_handlers(self):
        """終了シグナルハンドラーを設定"""
        def signal_handler(signum, frame):
            signal_name = "SIGINT" if signum == signal.SIGINT else "SIGTERM"
            logger.info(f"終了シグナルを受信しました: {signal_name}")
            self.shutdown_event.set()
            asyncio.create_task(self.shutdown())
        
        # Windows対応
        if sys.platform == "win32":
            signal.signal(signal.SIGINT, signal_handler)
            signal.signal(signal.SIGTERM, signal_handler)
        else:
            signal.signal(signal.SIGINT, signal_handler)
            signal.signal(signal.SIGTERM, signal_handler)
            signal.signal(signal.SIGHUP, signal_handler)
    
    async def shutdown(self):
        """アプリケーションを終了"""
        logger.info("アプリケーションを終了中...")
        self.running = False
        
        try:
            # Uvicornサーバーを停止
            if self.server:
                logger.info("バックエンドサーバーを停止中...")
                self.server.should_exit = True
                
                # サーバーの停止を待機
                for _ in range(50):  # 5秒間待機
                    if not self.server.started:
                        break
                    await asyncio.sleep(0.1)
                
                logger.info("バックエンドサーバーを停止しました")
            
            # プロセスを終了
            if self.backend_process:
                self.backend_process.terminate()
                self.backend_process.wait(timeout=5)
            
            if self.frontend_process:
                self.frontend_process.terminate()
                self.frontend_process.wait(timeout=5)
                
        except Exception as e:
            logger.error(f"シャットダウンエラー: {e}")
        finally:
            logger.info("アプリケーションを終了しました")
    
    async def run(self):
        """アプリケーションを実行"""
        logger.info("🚀 Academic Paper Manager を起動中...")
        logger.info("=" * 50)
        
        try:
            # 1. ディレクトリセットアップ
            self.setup_directories()
            
            # 2. 依存関係チェック
            if not self.check_dependencies():
                return False
            
            # 3. シグナルハンドラー設定
            self.setup_signal_handlers()
            
            # 4. バックエンド起動
            if not await self.start_backend():
                return False
            
            # 5. 起動完了を待機
            if not self.startup_complete.wait(timeout=10):
                logger.error("起動タイムアウト")
                return False
            
            # 6. ブラウザ起動
            self.open_browser()
            
            # 7. メインループ
            self.running = True
            logger.info("✅ アプリケーション起動完了!")
            logger.info("終了するには Ctrl+C を押してください")
            logger.info("=" * 50)
            
            # イベントループでシャットダウンを待機
            while self.running and not self.shutdown_event.is_set():
                await asyncio.sleep(1)
                
        except KeyboardInterrupt:
            logger.info("キーボード割り込みを受信")
        except Exception as e:
            logger.error(f"実行エラー: {e}")
            return False
        finally:
            await self.shutdown()
        
        return True


async def main():
    """メインエントリーポイント"""
    app = AcademicPaperManager()
    
    try:
        success = await app.run()
        sys.exit(0 if success else 1)
    except Exception as e:
        logger.error(f"予期しないエラーが発生しました: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())