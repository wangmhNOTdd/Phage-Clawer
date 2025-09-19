"""
论文下载模块
支持从PMC、SciHub等来源下载PDF文件
"""
import os
import logging
import time
import asyncio
import aiohttp
import aiofiles
from typing import List, Dict, Optional, Tuple
from pathlib import Path
import requests
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
import re

class PaperDownloader:
    """论文下载器"""
    
    def __init__(self, 
                 download_dir: str = "./downloads", 
                 max_concurrent: int = 5,
                 retry_attempts: int = 3,
                 delay_between_requests: float = 1.0):
        """
        初始化下载器
        
        Args:
            download_dir: 下载目录
            max_concurrent: 最大并发数
            retry_attempts: 重试次数
            delay_between_requests: 请求间延迟
        """
        self.download_dir = Path(download_dir)
        self.download_dir.mkdir(parents=True, exist_ok=True)
        
        self.max_concurrent = max_concurrent
        self.retry_attempts = retry_attempts
        self.delay_between_requests = delay_between_requests
        
        self.logger = logging.getLogger(__name__)
        
        # 请求头，模拟浏览器
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
    
    async def download_papers(self, papers: List[Dict]) -> List[Dict]:
        """
        批量下载论文
        
        Args:
            papers: 论文信息列表
            
        Returns:
            下载结果列表
        """
        semaphore = asyncio.Semaphore(self.max_concurrent)
        
        async with aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=300),
            headers=self.headers
        ) as session:
            tasks = []
            for paper in papers:
                task = self._download_single_paper(session, semaphore, paper)
                tasks.append(task)
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
        # 处理结果
        download_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                self.logger.error(f"下载论文时出错 {papers[i]['pmid']}: {result}")
                download_results.append({
                    "pmid": papers[i]["pmid"],
                    "success": False,
                    "error": str(result),
                    "file_path": None
                })
            else:
                download_results.append(result)
        
        return download_results
    
    async def _download_single_paper(self, 
                                   session: aiohttp.ClientSession, 
                                   semaphore: asyncio.Semaphore,
                                   paper: Dict) -> Dict:
        """下载单篇论文"""
        async with semaphore:
            pmid = paper["pmid"]
            pmc_id = paper.get("pmc_id", "")
            doi = paper.get("doi", "")
            
            self.logger.info(f"开始下载论文: {pmid}")
            
            # 生成文件名
            filename = self._generate_filename(paper)
            file_path = self.download_dir / filename
            
            # 检查文件是否已存在
            if file_path.exists():
                self.logger.info(f"文件已存在，跳过下载: {filename}")
                return {
                    "pmid": pmid,
                    "success": True,
                    "file_path": str(file_path),
                    "source": "local_cache"
                }
            
            # 尝试各种下载源
            download_sources = self._get_download_sources(pmid, pmc_id, doi)
            
            for source_name, url in download_sources.items():
                try:
                    await asyncio.sleep(self.delay_between_requests)
                    
                    success = await self._try_download_from_url(session, url, file_path, source_name)
                    
                    if success:
                        self.logger.info(f"成功下载论文 {pmid} 从 {source_name}")
                        return {
                            "pmid": pmid,
                            "success": True,
                            "file_path": str(file_path),
                            "source": source_name
                        }
                        
                except Exception as e:
                    self.logger.warning(f"从 {source_name} 下载失败: {e}")
                    continue
            
            # 所有源都失败
            self.logger.warning(f"无法下载论文: {pmid}")
            return {
                "pmid": pmid,
                "success": False,
                "error": "所有下载源都失败",
                "file_path": None
            }
    
    def _get_download_sources(self, pmid: str, pmc_id: str = "", doi: str = "") -> Dict[str, str]:
        """获取可能的下载源"""
        sources = {}
        
        # PMC PDF（如果有PMC ID）
        if pmc_id:
            sources["PMC"] = f"https://www.ncbi.nlm.nih.gov/pmc/articles/{pmc_id}/pdf/"
        
        # 一些开放获取的期刊源
        if doi:
            # PLoS期刊
            if "plos" in doi.lower():
                sources["PLoS"] = f"https://journals.plos.org/plosone/article/file?id={doi}&type=printable"
            
            # arXiv预印本
            if "arxiv" in doi.lower():
                arxiv_id = doi.split("/")[-1]
                sources["arXiv"] = f"https://arxiv.org/pdf/{arxiv_id}.pdf"
            
            # bioRxiv预印本
            if "biorxiv" in doi.lower():
                sources["bioRxiv"] = f"https://www.biorxiv.org/content/10.1101/{doi.split('/')[-1]}.full.pdf"
        
        # 其他开放获取数据库
        if pmc_id:
            sources["Europe PMC"] = f"https://europepmc.org/articles/{pmc_id}?pdf=render"
        
        return sources
    
    async def _try_download_from_url(self, 
                                   session: aiohttp.ClientSession, 
                                   url: str, 
                                   file_path: Path,
                                   source_name: str) -> bool:
        """尝试从指定URL下载文件"""
        for attempt in range(self.retry_attempts):
            try:
                async with session.get(url) as response:
                    if response.status == 200:
                        content_type = response.headers.get('Content-Type', '').lower()
                        
                        # 检查是否是PDF文件
                        if 'application/pdf' in content_type:
                            # 直接下载PDF
                            async with aiofiles.open(file_path, 'wb') as f:
                                async for chunk in response.content.iter_chunked(8192):
                                    await f.write(chunk)
                            
                            # 验证文件大小
                            if file_path.stat().st_size > 1024:  # 至少1KB
                                return True
                            else:
                                file_path.unlink()  # 删除空文件
                                return False
                        
                        elif 'text/html' in content_type:
                            # 可能是HTML页面，尝试解析PDF链接
                            html_content = await response.text()
                            pdf_url = await self._extract_pdf_link_from_html(html_content, url)
                            
                            if pdf_url:
                                # 递归下载PDF
                                await asyncio.sleep(self.delay_between_requests)
                                return await self._try_download_from_url(session, pdf_url, file_path, f"{source_name}_extracted")
                        
                    elif response.status == 429:  # Too Many Requests
                        wait_time = 2 ** attempt
                        self.logger.warning(f"请求过于频繁，等待 {wait_time} 秒后重试")
                        await asyncio.sleep(wait_time)
                        continue
                    
                    else:
                        self.logger.warning(f"HTTP错误 {response.status}: {url}")
                        return False
                        
            except Exception as e:
                if attempt == self.retry_attempts - 1:
                    self.logger.error(f"下载失败 (最后一次尝试): {e}")
                    return False
                else:
                    wait_time = 2 ** attempt
                    await asyncio.sleep(wait_time)
                    continue
        
        return False
    
    async def _extract_pdf_link_from_html(self, html_content: str, base_url: str) -> Optional[str]:
        """从HTML页面中提取PDF链接"""
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # 常见的PDF链接模式
            pdf_patterns = [
                r'href=["\']([^"\']*\.pdf[^"\']*)["\']',
                r'href=["\']([^"\']*download[^"\']*pdf[^"\']*)["\']',
                r'href=["\']([^"\']*pdf[^"\']*download[^"\']*)["\']'
            ]
            
            for pattern in pdf_patterns:
                matches = re.findall(pattern, html_content, re.IGNORECASE)
                for match in matches:
                    # 构建完整URL
                    if match.startswith('http'):
                        return match
                    else:
                        return urljoin(base_url, match)
            
            # 查找特定的链接元素
            pdf_links = soup.find_all('a', href=re.compile(r'\.pdf', re.IGNORECASE))
            if pdf_links:
                href = pdf_links[0].get('href')
                if href.startswith('http'):
                    return href
                else:
                    return urljoin(base_url, href)
            
        except Exception as e:
            self.logger.warning(f"解析HTML页面时出错: {e}")
        
        return None
    
    def _generate_filename(self, paper: Dict) -> str:
        """生成文件名"""
        pmid = paper["pmid"]
        title = paper.get("title", "")
        
        # 清理标题，移除特殊字符
        if title:
            clean_title = re.sub(r'[<>:"/\\|?*]', '', title)
            clean_title = re.sub(r'\s+', '_', clean_title)
            # 限制长度
            if len(clean_title) > 100:
                clean_title = clean_title[:100]
            filename = f"{pmid}_{clean_title}.pdf"
        else:
            filename = f"{pmid}.pdf"
        
        return filename
    
    def get_download_statistics(self) -> Dict:
        """获取下载统计信息"""
        if not self.download_dir.exists():
            return {"total_files": 0, "total_size": 0}
        
        pdf_files = list(self.download_dir.glob("*.pdf"))
        total_size = sum(f.stat().st_size for f in pdf_files)
        
        return {
            "total_files": len(pdf_files),
            "total_size": total_size,
            "total_size_mb": round(total_size / (1024 * 1024), 2)
        }
    
    def clean_failed_downloads(self):
        """清理下载失败的文件（小于1KB的PDF文件）"""
        if not self.download_dir.exists():
            return
        
        cleaned_count = 0
        for pdf_file in self.download_dir.glob("*.pdf"):
            if pdf_file.stat().st_size < 1024:
                pdf_file.unlink()
                cleaned_count += 1
                self.logger.info(f"删除无效文件: {pdf_file.name}")
        
        self.logger.info(f"清理了 {cleaned_count} 个无效文件")