#!/usr/bin/env python3
"""
arXiv PDFダウンロードテストスクリプト
"""

import asyncio
import httpx
import aiofiles
from pathlib import Path

async def test_arxiv_download():
    """テスト用のarXiv論文ダウンロード"""
    
    # テスト用のarXiv ID（有名な論文の例）
    test_arxiv_ids = [
        "1706.03762",  # Attention Is All You Need (Transformer論文)
        "1312.6114",   # Auto-Encoding Variational Bayes (VAE論文)
        "1409.3215"    # Sequence to Sequence Learning with Neural Networks
    ]
    
    download_dir = Path("test_downloads")
    download_dir.mkdir(exist_ok=True)
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        for arxiv_id in test_arxiv_ids:
            pdf_url = f"https://arxiv.org/pdf/{arxiv_id}.pdf"
            filename = download_dir / f"arxiv_{arxiv_id}.pdf"
            
            print(f"Downloading {arxiv_id} from {pdf_url}")
            
            try:
                response = await client.get(pdf_url, follow_redirects=True)
                response.raise_for_status()
                
                # PDFかどうかチェック
                content_type = response.headers.get("content-type", "")
                content_start = response.content[:10]
                
                print(f"Content-Type: {content_type}")
                print(f"Content start: {content_start[:20]}...")
                
                if "pdf" in content_type.lower() or content_start.startswith(b"%PDF"):
                    async with aiofiles.open(filename, "wb") as f:
                        await f.write(response.content)
                    print(f"✓ Successfully downloaded {arxiv_id} ({len(response.content)} bytes)")
                else:
                    print(f"✗ Not a PDF file: {content_type}")
                    
            except httpx.HTTPStatusError as e:
                print(f"✗ HTTP error for {arxiv_id}: {e.response.status_code}")
            except httpx.TimeoutException:
                print(f"✗ Timeout for {arxiv_id}")
            except Exception as e:
                print(f"✗ Error for {arxiv_id}: {str(e)}")
            
            print("-" * 50)

if __name__ == "__main__":
    print("Testing arXiv PDF downloads...")
    asyncio.run(test_arxiv_download())
