# Design Document

## Overview

学術論文管理・分析アプリは、Pythonベースのクロスプラットフォーム対応デスクトップアプリケーションです。FastAPIをバックエンドとし、React（TypeScript）をフロントエンドとするWebベースのUIを提供します。ローカルLLM（LM Studio）との連携により、プライバシーを保護しながら論文分析機能を実現します。

### 技術スタック
- **バックエンド**: Python 3.9+, FastAPI, SQLAlchemy, Pydantic
- **フロントエンド**: React 18, TypeScript, Tailwind CSS, Vite
- **データベース**: SQLite（ローカル）
- **LLM連携**: LM Studio API（OpenAI互換）
- **論文取得**: arxiv-py, Bio.Entrez（PubMed）
- **PDF処理**: PyMuPDF, pdfplumber
- **翻訳**: Google Translate API（オプション）
- **パッケージング**: PyInstaller（単一実行ファイル）
- **プロセス管理**: 統合サーバー起動、自動ポート管理
- **インストール**: ポータブル実行ファイル（インストーラー不要）

## Architecture

### システム構成

```mermaid
graph TB
    subgraph "Frontend (React)"
        UI[User Interface]
        State[State Management]
        API_Client[API Client]
    end
    
    subgraph "Backend (FastAPI)"
        Router[API Router]
        Service[Business Logic]
        Repository[Data Access]
    end
    
    subgraph "External Services"
        Arxiv[Arxiv API]
        PubMed[PubMed API]
        LM_Studio[LM Studio Server]
        Translate[Translation API]
    end
    
    subgraph "Local Storage"
        DB[(SQLite DB)]
        Files[PDF Files]
        Config[Config Files]
    end
    
    UI --> API_Client
    API_Client --> Router
    Router --> Service
    Service --> Repository
    Repository --> DB
    Service --> Arxiv
    Service --> PubMed
    Service --> LM_Studio
    Service --> Translate
    Service --> Files
    Service --> Config
```

### ディレクトリ構造

```
academic-paper-manager/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                 # FastAPI アプリケーション
│   │   ├── config.py               # 設定管理
│   │   ├── database.py             # データベース設定
│   │   ├── models/                 # SQLAlchemy モデル
│   │   │   ├── __init__.py
│   │   │   ├── paper.py
│   │   │   ├── qa_history.py
│   │   │   └── settings.py
│   │   ├── schemas/                # Pydantic スキーマ
│   │   │   ├── __init__.py
│   │   │   ├── paper.py
│   │   │   ├── qa.py
│   │   │   └── settings.py
│   │   ├── services/               # ビジネスロジック
│   │   │   ├── __init__.py
│   │   │   ├── paper_service.py
│   │   │   ├── search_service.py
│   │   │   ├── llm_service.py
│   │   │   └── translation_service.py
│   │   ├── repositories/           # データアクセス層
│   │   │   ├── __init__.py
│   │   │   ├── paper_repository.py
│   │   │   └── qa_repository.py
│   │   └── routers/                # API ルーター
│   │       ├── __init__.py
│   │       ├── papers.py
│   │       ├── search.py
│   │       ├── qa.py
│   │       └── settings.py
│   ├── requirements.txt
│   └── tests/
├── frontend/
│   ├── src/
│   │   ├── components/             # React コンポーネント
│   │   │   ├── Header.tsx
│   │   │   ├── PaperList.tsx
│   │   │   ├── QAPanel.tsx
│   │   │   ├── HistoryPanel.tsx
│   │   │   └── SettingsModal.tsx
│   │   ├── hooks/                  # カスタムフック
│   │   │   ├── usePapers.ts
│   │   │   ├── useQA.ts
│   │   │   └── useSettings.ts
│   │   ├── services/               # API クライアント
│   │   │   ├── api.ts
│   │   │   └── types.ts
│   │   ├── utils/                  # ユーティリティ
│   │   │   └── formatters.ts
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── package.json
│   ├── tailwind.config.js
│   └── vite.config.ts
├── data/                           # ローカルデータ
│   ├── papers/                     # ダウンロード済みPDF
│   ├── database.db                 # SQLite データベース
│   └── config.json                 # アプリケーション設定
├── scripts/
│   ├── build.py                    # ビルドスクリプト
│   └── setup.py                    # セットアップスクリプト
├── requirements.txt                # Python依存関係
├── package.json                    # Node.js依存関係
└── README.md
```

## Components and Interfaces

### バックエンドコンポーネント

#### 1. API Router Layer
- **PapersRouter**: 論文CRUD操作、検索、ダウンロード
- **QARouter**: Q&A機能、履歴管理
- **SettingsRouter**: 設定管理、認証情報

#### 2. Service Layer
- **PaperService**: 論文管理ビジネスロジック
- **SearchService**: Arxiv/PubMed検索統合
- **LLMService**: LM Studio連携、Q&A処理
- **TranslationService**: Abstract翻訳処理

#### 3. Repository Layer
- **PaperRepository**: 論文データアクセス
- **QARepository**: Q&A履歴データアクセス

### フロントエンドコンポーネント

#### 1. Layout Components
- **Header**: アプリ名、ステータス、設定・キャンセルボタン
- **MainLayout**: 全体レイアウト管理

#### 2. Feature Components
- **SearchPanel**: 検索フォーム（キーワード、日付範囲）
- **PaperList**: 論文一覧テーブル（フィルタリング、選択機能）
- **QAPanel**: Q&A入力・表示エリア
- **HistoryPanel**: Q&A履歴表示
- **SettingsModal**: 設定画面（自動ダウンロード、認証情報）

#### 3. UI Components
- **DataTable**: 再利用可能なテーブルコンポーネント
- **FilterInput**: フィルタリング入力
- **LoadingSpinner**: ローディング表示
- **StatusIndicator**: ステータス表示

### API インターフェース

#### Papers API
```typescript
GET    /api/papers              # 論文一覧取得
POST   /api/papers/search       # 論文検索
POST   /api/papers/download     # 論文ダウンロード
DELETE /api/papers/{id}         # 論文削除
GET    /api/papers/{id}/content # 論文内容取得
```

#### Q&A API
```typescript
POST   /api/qa/ask              # Q&A実行
GET    /api/qa/history          # 履歴取得
PUT    /api/qa/history/{id}     # 履歴更新
DELETE /api/qa/history/{id}     # 履歴削除
```

#### Settings API
```typescript
GET    /api/settings            # 設定取得
PUT    /api/settings            # 設定更新
POST   /api/settings/test-llm   # LLM接続テスト
```

## Data Models

### Paper Model
```python
class Paper(Base):
    id: int
    arxiv_id: str | None
    pubmed_id: str | None
    title: str
    authors: str
    journal: str | None
    published_date: date
    abstract: str
    abstract_ja: str | None
    pdf_path: str | None
    downloaded_at: datetime | None
    created_at: datetime
    updated_at: datetime
```

### QA History Model
```python
class QAHistory(Base):
    id: int
    paper_id: int
    question: str
    answer: str
    created_at: datetime
    updated_at: datetime
    
    # Relationship
    paper: Paper
```

### Settings Model
```python
class Settings(Base):
    id: int
    key: str
    value: str
    encrypted: bool
    created_at: datetime
    updated_at: datetime
```

### Configuration Schema
```python
class AppConfig(BaseModel):
    auto_download: AutoDownloadConfig
    llm: LLMConfig
    translation: TranslationConfig
    journals: Dict[str, JournalConfig]

class AutoDownloadConfig(BaseModel):
    enabled: bool
    categories: List[str]
    journals: List[str]
    days_back: int = 3

class LLMConfig(BaseModel):
    provider: str = "lm_studio"
    base_url: str = "http://localhost:1234"
    model: str
    api_key: str | None

class JournalConfig(BaseModel):
    name: str
    api_key: str | None
    username: str | None
    token: str | None
    info_url: str
```

## Error Handling

### エラー分類と処理戦略

#### 1. API エラー
- **外部API障害**: Arxiv/PubMed接続エラー
  - リトライ機構（指数バックオフ）
  - フォールバック処理
  - ユーザーへの適切な通知

#### 2. LLM エラー
- **LM Studio接続エラー**: サーバー未起動、モデル未ロード
  - 接続テスト機能
  - 設定ガイダンス表示
  - グレースフルデグラデーション

#### 3. ファイルシステムエラー
- **PDF保存エラー**: ディスク容量不足、権限エラー
  - 事前容量チェック
  - 代替保存場所提案
  - 部分的成功の処理

#### 4. データベースエラー
- **SQLite エラー**: ロック、破損
  - 自動バックアップ
  - 復旧機能
  - データ整合性チェック

### エラーレスポンス形式
```python
class ErrorResponse(BaseModel):
    error: bool = True
    message: str
    code: str
    details: Dict[str, Any] | None = None
    retry_after: int | None = None
```

## Testing Strategy

### テスト構成

#### 1. バックエンドテスト
- **Unit Tests**: 各サービス、リポジトリの単体テスト
- **Integration Tests**: API エンドポイントの統合テスト
- **E2E Tests**: 外部API連携テスト（モック使用）

#### 2. フロントエンドテスト
- **Component Tests**: React コンポーネントテスト（React Testing Library）
- **Hook Tests**: カスタムフックテスト
- **Integration Tests**: API連携テスト（MSW使用）

#### 3. システムテスト
- **Cross-Platform Tests**: Windows/Mac/Linux での動作確認
- **Performance Tests**: 大量データ処理性能テスト
- **Security Tests**: 認証情報暗号化テスト

### テストデータ管理
- **Fixtures**: テスト用論文データ、設定データ
- **Mocks**: 外部API、LLMレスポンスモック
- **Test Database**: インメモリSQLiteテストDB

### CI/CD パイプライン
```yaml
# GitHub Actions workflow
- Lint & Format Check (Python: black, flake8 / JS: ESLint, Prettier)
- Unit Tests (pytest, Jest)
- Integration Tests
- Build Executable (PyInstaller)
- Cross-Platform Testing (Windows, macOS, Ubuntu)
```

## 容易な起動停止・インストール設計

### インストール方式
- **ポータブル実行ファイル**: インストーラー不要、ダウンロード後即実行可能
- **単一ファイル配布**: PyInstaller --onefile オプションによる依存関係内包
- **初回起動時自動セットアップ**: 必要なディレクトリ・設定ファイル自動生成
- **アンインストール**: 実行ファイル削除のみ（設定保持オプション付き）

### 起動停止メカニズム
- **統合プロセス管理**: 単一実行ファイルでバックエンド・フロントエンド統合起動
- **自動ポート検出**: 利用可能ポートの自動検出・割り当て
- **グレースフルシャットダウン**: Ctrl+C、ウィンドウクローズでの適切な終了処理
- **バックグラウンド実行**: システムトレイ常駐オプション（オプション機能）

### プロセス構成
```python
# main.py - エントリーポイント
def main():
    # 1. 設定ファイル・ディレクトリ初期化
    # 2. 利用可能ポート検出
    # 3. FastAPIサーバー起動（別スレッド）
    # 4. フロントエンドビルド済みファイル配信
    # 5. デフォルトブラウザでUI自動オープン
    # 6. 終了シグナル監視
```

### 設定・データ管理
- **ポータブルモード**: 実行ファイル同階層にdata/フォルダ作成
- **システムインストールモード**: OS標準設定場所使用
- **初回起動ウィザード**: LM Studio接続設定、基本設定ガイド

### 起動フロー
```mermaid
flowchart TD
    A[実行ファイル起動] --> B{初回起動?}
    B -->|Yes| C[セットアップウィザード]
    B -->|No| D[設定ファイル読み込み]
    C --> E[ディレクトリ作成]
    D --> F[ポート検出]
    E --> F
    F --> G[FastAPIサーバー起動]
    G --> H[ブラウザ自動オープン]
    H --> I[アプリケーション実行中]
    I --> J{終了シグナル?}
    J -->|No| I
    J -->|Yes| K[グレースフルシャットダウン]
    K --> L[終了]
```

## クロスプラットフォーム対応

### 実行環境対応
- **Python 3.9+**: Windows/Mac/Linux共通サポート
- **パッケージング**: PyInstaller による単一実行ファイル生成
- **依存関係管理**: requirements.txt + pip-tools
- **ネイティブ実行ファイル**: 各OS用バイナリ個別ビルド

### OS固有の考慮事項
- **ファイルパス**: pathlib使用による統一的パス処理
- **設定保存場所**: 
  - Windows: `%APPDATA%/AcademicPaperManager` または `./data/`
  - macOS: `~/Library/Application Support/AcademicPaperManager` または `./data/`
  - Linux: `~/.config/AcademicPaperManager` または `./data/`
- **PDF表示**: システムデフォルトPDFビューアー連携
- **ファイアウォール**: ローカルホスト通信のみ（外部アクセス不要）

### 配布・更新
- **GitHub Releases**: OS別実行ファイル配布
- **自動更新チェック**: 新バージョン通知機能（オプション）
- **設定移行**: バージョンアップ時の設定・データ自動移行

### LM Studio連携設計
- **API互換性**: OpenAI API形式での通信
- **自動検出**: デフォルトポート（1234）での接続試行
- **設定柔軟性**: カスタムURL、ポート設定対応
- **モデル選択**: 利用可能モデル一覧取得・選択機能
- **接続テスト**: 設定画面での接続確認機能