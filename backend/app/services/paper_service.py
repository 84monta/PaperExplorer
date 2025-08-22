"""
論文のダウンロードとファイル操作を管理するサービス
"""

import os
import asyncio
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime, date
import httpx
import aiofiles
from fastapi import HTTPException
from sqlalchemy.orm import Session

from ..repositories.paper_repository import PaperRepository
from ..models.paper import Paper
from ..schemas.paper import PaperDownloadResponse, PaperSearchResult
from .translation_service import get_translation_service
from .settings_service import SettingsService


class PaperService:
    """論文管理とダウンロード操作のためのサービスクラス"""
    
    def __init__(self, db: Session, download_dir: str = "data/papers"):
        self.db = db
        self.paper_repo = PaperRepository(db)
        self.download_dir = Path(download_dir)
        self.download_dir.mkdir(parents=True, exist_ok=True)
        
        settings_service = SettingsService(db)
        app_config = settings_service.get_app_config()
        
        if app_config.translation.provider == "lm_studio":
            lm_studio_config = {
                'base_url': app_config.llm.base_url,
                'model': app_config.llm.model,
                'api_key': app_config.llm.api_key,
                'timeout': app_config.llm.timeout
            }
            self.translation_service = get_translation_service(
                provider="lm_studio",
                lm_studio_config=lm_studio_config
            )
        else:
            self.translation_service = get_translation_service(
                provider=app_config.translation.provider
            )
    
    def create_paper_from_search_result(self, paper_data: PaperSearchResult) -> Optional[Paper]:
        """
        Create a paper record from search result data.
        """
        try:
            if not paper_data.title:
                return None

            paper_create_data = {
                "title": paper_data.title.strip(),
                "authors": paper_data.authors.strip(),
                "abstract": paper_data.abstract.strip(),
                "journal": paper_data.journal.strip() if paper_data.journal else None,
                "published_date": paper_data.published_date or date.today(),
                "arxiv_id": paper_data.arxiv_id,
                "pubmed_id": paper_data.pubmed_id
            }
            
            paper_create_data = {k: v for k, v in paper_create_data.items() if v is not None}
            
            created_paper = self.paper_repo.create(paper_create_data)
            return created_paper
            
        except Exception as e:
            print(f"Error creating paper from search result: {e}")
            return None

    def create_paper(self, paper_data: Dict[str, Any]) -> Optional[Paper]:
        """
        Create a paper record from paper data.
        """
        try:
            if not paper_data.get('title'):
                return None

            # 日付の処理
            published_date = paper_data.get('published_date')
            if isinstance(published_date, str):
                try:
                    published_date = datetime.strptime(published_date, '%Y-%m-%d').date()
                except (ValueError, TypeError):
                    published_date = date.today()
            elif not published_date:
                published_date = date.today()

            # 必要なフィールドを準備
            paper_create_data = {
                "title": paper_data.get('title', '').strip(),
                "authors": paper_data.get('authors', '').strip(),
                "abstract": paper_data.get('abstract', '').strip(),
                "journal": paper_data.get('journal', '').strip() if paper_data.get('journal') else None,
                "published_date": published_date,
                "arxiv_id": paper_data.get('arxiv_id'),
                "pubmed_id": paper_data.get('pubmed_id')
            }
            
            # None値をフィルタリング
            paper_create_data = {k: v for k, v in paper_create_data.items() if v is not None}
            
            created_paper = self.paper_repo.create(paper_create_data)
            return created_paper
            
        except Exception as e:
            print(f"Error creating paper: {e}")
            return None

    async def download_paper_pdf(self, paper: Paper) -> Dict[str, Any]:
        """
        単一の論文のPDFをダウンロードする
        """
        try:
            print(f"Attempting to download paper: ID={paper.id}, Title='{paper.title}', arXiv={paper.arxiv_id}, PubMed={paper.pubmed_id}")
            
            if paper.pdf_path and os.path.exists(paper.pdf_path):
                print(f"Paper {paper.id} already downloaded at {paper.pdf_path}")
                return {
                    "paper_id": paper.id,
                    "status": "already_downloaded",
                    "message": "PDFは既に存在します",
                    "path": paper.pdf_path
                }
            
            pdf_url = self._get_pdf_url(paper)
            if not pdf_url:
                print(f"No PDF URL available for paper {paper.id}")
                return {
                    "paper_id": paper.id,
                    "status": "error",
                    "message": "この論文のPDF URLが利用できません"
                }
            
            print(f"Downloading PDF from: {pdf_url}")
            
            filename = self._generate_filename(paper)
            file_path = self.download_dir / filename
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(pdf_url, follow_redirects=True)
                response.raise_for_status()
                
                content_type = response.headers.get("content-type", "")
                if "pdf" not in content_type.lower() and not pdf_url.endswith(".pdf"):
                    content_start = response.content[:10]
                    if not content_start.startswith(b"%PDF"):
                        return {
                            "paper_id": paper.id,
                            "status": "error",
                            "message": f"ダウンロードしたコンテンツはPDFではありません (content-type: {content_type})"
                        }
                
                async with aiofiles.open(file_path, "wb") as f:
                    await f.write(response.content)
            
            updated_paper = self.paper_repo.update_download_status(paper.id, str(file_path))
            if not updated_paper:
                if file_path.exists():
                    file_path.unlink()
                return {
                    "paper_id": paper.id,
                    "status": "error",
                    "message": "ダウンロード後のデータベース更新に失敗しました"
                }
            
            return {
                "paper_id": paper.id,
                "status": "success",
                "message": "PDFのダウンロードが完了しました",
                "path": str(file_path),
                "size": len(response.content)
            }
            
        except httpx.HTTPStatusError as e:
            return {
                "paper_id": paper.id,
                "status": "error",
                "message": f"HTTPエラー {e.response.status_code}: {e.response.text}"
            }
        except httpx.TimeoutException:
            return {
                "paper_id": paper.id,
                "status": "error",
                "message": "ダウンロードがタイムアウトしました"
            }
        except Exception as e:
            return {
                "paper_id": paper.id,
                "status": "error",
                "message": f"ダウンロードに失敗しました: {str(e)}"
            }
    
    async def download_papers_batch(self, paper_ids: List[int]) -> PaperDownloadResponse:
        """
        Download multiple papers in batch
        """
        successful_downloads = []
        failed_downloads = []
        
        papers = []
        for paper_id in paper_ids:
            paper = self.paper_repo.get(paper_id)
            if paper:
                papers.append(paper)
            else:
                failed_downloads.append({
                    "paper_id": paper_id,
                    "error": "Paper not found in database"
                })
        
        semaphore = asyncio.Semaphore(3)
        
        async def download_with_semaphore(paper):
            async with semaphore:
                return await self.download_paper_pdf(paper)
        
        download_tasks = [download_with_semaphore(paper) for paper in papers]
        results = await asyncio.gather(*download_tasks, return_exceptions=True)
        
        for result in results:
            if isinstance(result, Exception):
                failed_downloads.append({
                    "paper_id": "unknown",
                    "error": f"Unexpected error: {str(result)}"
                })
            elif result["status"] == "success" or result["status"] == "already_downloaded":
                successful_downloads.append(result["paper_id"])
            else:
                failed_downloads.append({
                    "paper_id": result["paper_id"],
                    "error": result["message"]
                })
        
        return PaperDownloadResponse(
            successful_downloads=successful_downloads,
            failed_downloads=failed_downloads,
            total_requested=len(paper_ids),
            total_successful=len(successful_downloads),
            total_failed=len(failed_downloads)
        )
    
    def _get_pdf_url(self, paper: Paper) -> Optional[str]:
        """
        Get PDF download URL for a paper based on its source
        """
        if paper.arxiv_id:
            return f"https://arxiv.org/pdf/{paper.arxiv_id}.pdf"
        elif paper.pubmed_id:
            # For PubMed papers, try to construct PDF URL using common patterns
            # Note: This may not work for all publishers
            return f"https://www.ncbi.nlm.nih.gov/pmc/articles/PMC{paper.pubmed_id}/pdf/"
        
        return None
    
    def _generate_filename(self, paper: Paper) -> str:
        """
        Generate a safe filename for the PDF
        """
        if paper.arxiv_id:
            base_name = f"arxiv_{paper.arxiv_id.replace('/', '_')}"
        elif paper.pubmed_id:
            base_name = f"pubmed_{paper.pubmed_id}"
        else:
            base_name = f"paper_{paper.id}"
        
        title_part = "".join(c for c in paper.title[:50] if c.isalnum() or c in (' ', '-', '_')).strip()
        title_part = title_part.replace(' ', '_')
        
        if title_part:
            filename = f"{base_name}_{title_part}.pdf"
        else:
            filename = f"{base_name}.pdf"
        
        return filename
    
    def get_paper_file_path(self, paper_id: int) -> Optional[str]:
        """
        Get the file path for a downloaded paper
        """
        paper = self.paper_repo.get(paper_id)
        if paper and paper.pdf_path and os.path.exists(paper.pdf_path):
            return paper.pdf_path
        return None
    
    def delete_paper_file(self, paper_id: int) -> bool:
        """
        Delete paper PDF file and update database
        """
        try:
            paper = self.paper_repo.get(paper_id)
            if not paper:
                return False
            
            if paper.pdf_path and os.path.exists(paper.pdf_path):
                os.remove(paper.pdf_path)
            
            paper.pdf_path = None
            paper.downloaded_at = None
            self.db.commit()
            
            return True
        except Exception:
            self.db.rollback()
            return False
    
    def get_download_stats(self) -> Dict[str, Any]:
        """
        Get download statistics including journal breakdown.
        """
        downloaded_papers = self.paper_repo.count_papers(downloaded_only=True)
        journal_stats = self.paper_repo.get_download_stats_by_journal()
        
        total_size = 0
        downloaded_paper_list = self.paper_repo.get_downloaded_papers(limit=10000) # Increase limit for size calculation
        for paper in downloaded_paper_list:
            if paper.pdf_path and os.path.exists(paper.pdf_path):
                try:
                    total_size += os.path.getsize(paper.pdf_path)
                except OSError:
                    pass
        
        return {
            "downloaded_papers_count": downloaded_papers,
            "journal_breakdown": journal_stats,
            "total_file_size_bytes": total_size,
            "total_file_size_mb": round(total_size / (1024 * 1024), 2)
        }
    
    async def translate_paper_abstract(self, paper_id: int) -> Dict[str, Any]:
        """
        Translate paper abstract to Japanese
        """
        try:
            paper = self.paper_repo.get(paper_id)
            if not paper:
                return {
                    "paper_id": paper_id,
                    "status": "error",
                    "message": "論文が見つかりません"
                }
            
            if not paper.abstract:
                return {
                    "paper_id": paper_id,
                    "status": "error",
                    "message": "この論文にはAbstractがありません"
                }
            
            if paper.abstract_ja:
                return {
                    "paper_id": paper_id,
                    "status": "already_translated",
                    "message": "既に翻訳済みです",
                    "translation": paper.abstract_ja
                }
            
            translation = await self.translation_service.translate_abstract(paper.abstract)
            
            if not translation:
                return {
                    "paper_id": paper_id,
                    "status": "error",
                    "message": "翻訳に失敗しました"
                }
            
            updated_paper = self.paper_repo.update_abstract_translation(paper_id, translation)
            if not updated_paper:
                return {
                    "paper_id": paper_id,
                    "status": "error",
                    "message": "翻訳結果の保存に失敗しました"
                }
            
            return {
                "paper_id": paper_id,
                "status": "success",
                "message": "翻訳が完了しました",
                "translation": translation
            }
            
        except Exception as e:
            return {
                "paper_id": paper_id,
                "status": "error",
                "message": f"翻訳処理中にエラーが発生しました: {str(e)}"
            }
    
    async def translate_papers_batch(self, paper_ids: List[int]) -> Dict[str, Any]:
        """
        Translate multiple paper abstracts in batch
        """
        successful_translations = []
        failed_translations = []
        
        semaphore = asyncio.Semaphore(2)
        
        async def translate_with_semaphore(paper_id):
            async with semaphore:
                return await self.translate_paper_abstract(paper_id)
        
        translation_tasks = [translate_with_semaphore(paper_id) for paper_id in paper_ids]
        results = await asyncio.gather(*translation_tasks, return_exceptions=True)
        
        for result in results:
            if isinstance(result, Exception):
                failed_translations.append({
                    "paper_id": "unknown",
                    "error": f"予期しないエラー: {str(result)}"
                })
            elif result["status"] == "success" or result["status"] == "already_translated":
                successful_translations.append(result["paper_id"])
            else:
                failed_translations.append({
                    "paper_id": result["paper_id"],
                    "error": result["message"]
                })
        
        return {
            "successful_translations": successful_translations,
            "failed_translations": failed_translations,
            "total_requested": len(paper_ids),
            "total_successful": len(successful_translations),
            "total_failed": len(failed_translations)
        }
    
    async def download_papers(self, download_request) -> Dict[str, Any]:
        """
        Download papers based on download request.
        """
        try:
            # すべての論文が既にダウンロード済みかチェック
            all_already_downloaded = True
            papers_to_download = []
            
            for paper_id in download_request.paper_ids:
                paper = self.paper_repo.get(paper_id)
                if paper:
                    if not paper.pdf_path or not os.path.exists(paper.pdf_path):
                        all_already_downloaded = False
                        papers_to_download.append(paper_id)
                else:
                    all_already_downloaded = False
            
            if all_already_downloaded:
                return {
                    "success": True,
                    "message": "選択した論文はすべてダウンロード済みです",
                    "successful_downloads": [],
                    "failed_downloads": [],
                    "total_successful": 0,
                    "total_failed": 0,
                    "all_already_downloaded": True
                }
            
            # ダウンロードが必要な論文だけ処理
            result = await self.download_papers_batch(papers_to_download)
            
            return {
                "success": result.total_successful > 0,
                "message": f"Downloaded {result.total_successful}/{result.total_requested} papers",
                "successful_downloads": result.successful_downloads,
                "failed_downloads": result.failed_downloads,
                "total_successful": result.total_successful,
                "total_failed": result.total_failed,
                "all_already_downloaded": False
            }
            
        except Exception as e:
            return {
                "success": False,
                "message": f"Download failed: {str(e)}",
                "error": str(e)
            }
