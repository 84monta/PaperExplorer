# Academic Paper Manager

学術論文の検索、ダウンロード、分析を行うデスクトップアプリケーション

## 機能

- **論文検索**: ArXiv、PubMedから論文を検索
- **自動ダウンロード**: 指定した条件で論文を自動取得
- **Q&A機能**: LLMを使用した論文内容への質問応答
- **翻訳機能**: 論文要約の自動翻訳
- **管理機能**: ダウンロードした論文の整理・管理

## 必要な環境

- Python 3.9以上
- Node.js 18以上 (フロントエンド開発時)
- LM Studio (Q&A機能使用時)

## クイックスタート

### 方法1: 簡単セットアップ（推奨）
```bash
# 1. リポジトリのクローン
git clone <repository-url>
cd academic-paper-manager

# 2. クイックセットアップ実行
python quick_setup.py

# 3. アプリケーション起動
python main.py
```

### 方法2: 完全セットアップ
```bash
# 1. リポジトリのクローン
git clone <repository-url>
cd academic-paper-manager

# 2. 完全セットアップ実行
python setup.py

# 3. アプリケーション起動
python main.py
```

### 方法3: 手動セットアップ
```bash
# 1. Python依存関係のインストール
pip install -r requirements.txt

# 2. フロントエンドセットアップ（オプション）
python setup_frontend.py

# 3. アプリケーション起動
python main.py
```

## セットアップでエラーが発生した場合

### Python 3.13でのPyInstallerエラー
```bash
# 最新版のPyInstallerをインストール
pip install pyinstaller>=6.10.0
```

### npmが見つからないエラー
```bash
# Node.jsを再インストールするか、フロントエンドなしで起動
python main.py --no-browser

# または、フロントエンドセットアップを個別実行
python setup_frontend.py
```

### 依存関係の競合エラー
```bash
# 仮想環境を作成して再試行
python -m venv venv
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate

# 依存関係を再インストール
python quick_setup.py
```

## 起動オプション

```bash
# 基本起動
python main.py

# ブラウザを自動で開かない
python main.py --no-browser

# 異なるポートで起動
python main.py --port 8001

# 異なるホストで起動
python main.py --host 0.0.0.0
```

## 開発環境のセットアップ

### バックエンド開発
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8001
```

### フロントエンド開発
```bash
cd frontend
npm install
npm run dev
```

### テスト実行
```bash
# 全テスト実行
python scripts/run_tests.py

# バックエンドテストのみ
python -m pytest backend/tests/ -v

# フロントエンドテストのみ
cd frontend && npm run test:run
```

## ビルド・パッケージング

### 現在のプラットフォーム用ビルド
```bash
python build.py build
```

### 全プラットフォーム用ビルド設定
```bash
python build.py build-all
```

### インストーラー作成
```bash
python build.py installer
```

### 完全ビルドプロセス
```bash
python build.py all
```

## 設定

`.env` ファイルで各種設定を行えます：

```env
# LM Studio設定
LLM_BASE_URL=http://localhost:1234
LLM_MODEL=your-model-name

# 翻訳設定
TRANSLATION_ENABLED=true
GOOGLE_TRANSLATE_API_KEY=your-api-key

# 自動ダウンロード設定
AUTO_DOWNLOAD_ENABLED=true
AUTO_DOWNLOAD_DAYS_BACK=3

# デバッグモード
DEBUG=false
```

## 使用方法

1. **論文検索**: 検索パネルでキーワードを入力
2. **論文ダウンロード**: 検索結果から論文を選択してダウンロード
3. **Q&A**: ダウンロードした論文に対して質問
4. **設定**: 右上の設定ボタンから各種設定を変更

## トラブルシューティング

### LM Studioが見つからない場合
1. [LM Studio](https://lmstudio.ai/)をインストール
2. 適切なモデルをダウンロード
3. サーバーを起動（通常はポート1234）
4. アプリの設定でLLM_BASE_URLを確認

### 依存関係のエラー
```bash
# 依存関係を再インストール
python quick_setup.py

# または手動で
pip install --upgrade pip
pip install -r requirements.txt
```

### フロントエンドビルドエラー
```bash
# Node.jsとnpmのバージョン確認
node --version
npm --version

# フロントエンドセットアップ
python setup_frontend.py

# 手動ビルド
cd frontend
npm install
npm run build
```

### ポートが使用中のエラー
```bash
# 異なるポートで起動
python main.py --port 8001
```

### データベースエラー
```bash
# データディレクトリを削除して再作成
rm -rf data/
python main.py
```

## ファイル構造

```
academic-paper-manager/
├── backend/           # バックエンドAPI
├── frontend/          # フロントエンドUI
├── scripts/           # ビルド・テストスクリプト
├── data/             # アプリケーションデータ
├── main.py           # メインエントリーポイント
├── setup.py          # セットアップスクリプト
├── quick_setup.py    # クイックセットアップ
└── requirements.txt  # Python依存関係
```

## 開発状況

- [x] プロジェクト基盤とコア構造
- [x] データベースとモデル
- [x] バックエンドAPI基盤
- [x] 論文検索機能
- [x] 論文ダウンロード機能
- [x] LLM連携とQ&A機能
- [x] 翻訳機能
- [x] 設定管理機能
- [x] フロントエンドUI
- [x] 統合とポリッシュ
- [x] テストとビルド

## 貢献

1. フォークしてください
2. フィーチャーブランチを作成してください (`git checkout -b feature/AmazingFeature`)
3. 変更をコミットしてください (`git commit -m 'Add some AmazingFeature'`)
4. ブランチにプッシュしてください (`git push origin feature/AmazingFeature`)
5. プルリクエストを開いてください

## ライセンス

MIT License

## サポート

問題が発生した場合は、以下を試してください：

1. `python quick_setup.py` を実行
2. 仮想環境を作成して再試行
3. [Issues](https://github.com/your-repo/academic-paper-manager/issues) で報告

## 更新履歴

### v1.0.0
- 初回リリース
- ArXiv、PubMed検索機能
- LLM統合Q&A機能
- 自動翻訳機能
- クロスプラットフォーム対応