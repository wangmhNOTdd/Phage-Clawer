"""
数据管理模块
处理论文元数据的存储、检索和管理
"""
import json
import csv
import logging
from typing import List, Dict, Optional, Set
from pathlib import Path
from datetime import datetime
import pandas as pd

class DataManager:
    """数据管理器"""
    
    def __init__(self, data_dir: str = "./data"):
        """
        初始化数据管理器
        
        Args:
            data_dir: 数据存储目录
        """
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        self.papers_file = self.data_dir / "papers.json"
        self.papers_csv = self.data_dir / "papers.csv"
        self.download_log = self.data_dir / "download_log.json"
        
        self.logger = logging.getLogger(__name__)
        
        # 加载已存在的数据
        self.papers_data = self._load_papers_data()
        self.download_history = self._load_download_history()
    
    def _load_papers_data(self) -> List[Dict]:
        """加载论文数据"""
        if self.papers_file.exists():
            try:
                with open(self.papers_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                self.logger.error(f"加载论文数据失败: {e}")
                return []
        return []
    
    def _load_download_history(self) -> List[Dict]:
        """加载下载历史"""
        if self.download_log.exists():
            try:
                with open(self.download_log, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                self.logger.error(f"加载下载历史失败: {e}")
                return []
        return []
    
    def save_papers(self, papers: List[Dict]) -> int:
        """
        保存论文数据
        
        Args:
            papers: 论文信息列表
            
        Returns:
            新增论文数量
        """
        if not papers:
            return 0
        
        # 获取已存在的PMID集合
        existing_pmids = {paper["pmid"] for paper in self.papers_data}
        
        # 过滤出新论文
        new_papers = []
        updated_count = 0
        
        for paper in papers:
            pmid = paper["pmid"]
            if pmid not in existing_pmids:
                new_papers.append(paper)
            else:
                # 更新现有论文信息
                for i, existing_paper in enumerate(self.papers_data):
                    if existing_paper["pmid"] == pmid:
                        self.papers_data[i] = paper
                        updated_count += 1
                        break
        
        # 添加新论文
        self.papers_data.extend(new_papers)
        
        # 保存到文件
        self._save_papers_to_files()
        
        self.logger.info(f"保存了 {len(new_papers)} 篇新论文，更新了 {updated_count} 篇论文")
        return len(new_papers)
    
    def _save_papers_to_files(self):
        """保存论文数据到文件"""
        try:
            # 保存JSON格式
            with open(self.papers_file, 'w', encoding='utf-8') as f:
                json.dump(self.papers_data, f, ensure_ascii=False, indent=2)
            
            # 保存CSV格式
            if self.papers_data:
                df = pd.DataFrame(self.papers_data)
                
                # 处理列表类型的列
                if 'authors' in df.columns:
                    df['authors'] = df['authors'].apply(lambda x: '; '.join(x) if isinstance(x, list) else x)
                if 'keywords' in df.columns:
                    df['keywords'] = df['keywords'].apply(lambda x: '; '.join(x) if isinstance(x, list) else x)
                
                df.to_csv(self.papers_csv, index=False, encoding='utf-8-sig')
            
            self.logger.info(f"论文数据已保存到 {self.papers_file} 和 {self.papers_csv}")
            
        except Exception as e:
            self.logger.error(f"保存论文数据失败: {e}")
    
    def log_download_result(self, download_results: List[Dict]):
        """记录下载结果"""
        timestamp = datetime.now().isoformat()
        
        for result in download_results:
            log_entry = {
                "timestamp": timestamp,
                "pmid": result["pmid"],
                "success": result["success"],
                "source": result.get("source", ""),
                "file_path": result.get("file_path", ""),
                "error": result.get("error", "")
            }
            self.download_history.append(log_entry)
        
        # 保存下载历史
        try:
            with open(self.download_log, 'w', encoding='utf-8') as f:
                json.dump(self.download_history, f, ensure_ascii=False, indent=2)
        except Exception as e:
            self.logger.error(f"保存下载历史失败: {e}")
    
    def get_papers_by_keywords(self, keywords: List[str]) -> List[Dict]:
        """
        根据关键词搜索论文
        
        Args:
            keywords: 关键词列表
            
        Returns:
            匹配的论文列表
        """
        matching_papers = []
        keywords_lower = [kw.lower() for kw in keywords]
        
        for paper in self.papers_data:
            # 检查标题、摘要和关键词
            text_to_search = (
                paper.get("title", "").lower() + " " +
                paper.get("abstract", "").lower() + " " +
                " ".join(paper.get("keywords", [])).lower()
            )
            
            if any(keyword in text_to_search for keyword in keywords_lower):
                matching_papers.append(paper)
        
        return matching_papers
    
    def get_papers_by_date_range(self, start_date: str, end_date: str = "") -> List[Dict]:
        """
        根据日期范围获取论文
        
        Args:
            start_date: 开始日期 (YYYY-MM-DD)
            end_date: 结束日期 (YYYY-MM-DD)，空字符串表示今天
            
        Returns:
            日期范围内的论文列表
        """
        if not end_date:
            end_date = datetime.now().strftime("%Y-%m-%d")
        
        matching_papers = []
        
        for paper in self.papers_data:
            pub_date = paper.get("pub_date", "")
            if pub_date and start_date <= pub_date <= end_date:
                matching_papers.append(paper)
        
        return matching_papers
    
    def get_downloaded_papers(self) -> List[Dict]:
        """获取已下载的论文列表"""
        downloaded_pmids = set()
        
        for entry in self.download_history:
            if entry["success"]:
                downloaded_pmids.add(entry["pmid"])
        
        return [paper for paper in self.papers_data if paper["pmid"] in downloaded_pmids]
    
    def get_pending_downloads(self) -> List[Dict]:
        """获取待下载的论文列表"""
        downloaded_pmids = set()
        
        for entry in self.download_history:
            if entry["success"]:
                downloaded_pmids.add(entry["pmid"])
        
        return [paper for paper in self.papers_data if paper["pmid"] not in downloaded_pmids]
    
    def get_statistics(self) -> Dict:
        """获取统计信息"""
        total_papers = len(self.papers_data)
        downloaded_count = len(self.get_downloaded_papers())
        pending_count = total_papers - downloaded_count
        
        # 统计期刊分布
        journal_counts = {}
        for paper in self.papers_data:
            journal = paper.get("journal", "Unknown")
            journal_counts[journal] = journal_counts.get(journal, 0) + 1
        
        # 统计年份分布
        year_counts = {}
        for paper in self.papers_data:
            pub_date = paper.get("pub_date", "")
            if pub_date:
                year = pub_date.split("-")[0]
                year_counts[year] = year_counts.get(year, 0) + 1
        
        # 统计下载成功率
        total_download_attempts = len(self.download_history)
        successful_downloads = sum(1 for entry in self.download_history if entry["success"])
        success_rate = (successful_downloads / total_download_attempts * 100) if total_download_attempts > 0 else 0
        
        return {
            "total_papers": total_papers,
            "downloaded_papers": downloaded_count,
            "pending_downloads": pending_count,
            "download_success_rate": round(success_rate, 2),
            "top_journals": sorted(journal_counts.items(), key=lambda x: x[1], reverse=True)[:10],
            "papers_by_year": sorted(year_counts.items()),
            "last_update": datetime.now().isoformat()
        }
    
    def export_to_csv(self, output_file: str = None, papers: List[Dict] = None):
        """
        导出论文数据到CSV文件
        
        Args:
            output_file: 输出文件路径
            papers: 要导出的论文列表，默认导出所有论文
        """
        if output_file is None:
            output_file = self.data_dir / f"papers_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        
        if papers is None:
            papers = self.papers_data
        
        if not papers:
            self.logger.warning("没有论文数据可导出")
            return
        
        try:
            df = pd.DataFrame(papers)
            
            # 处理列表类型的列
            if 'authors' in df.columns:
                df['authors'] = df['authors'].apply(lambda x: '; '.join(x) if isinstance(x, list) else x)
            if 'keywords' in df.columns:
                df['keywords'] = df['keywords'].apply(lambda x: '; '.join(x) if isinstance(x, list) else x)
            
            df.to_csv(output_file, index=False, encoding='utf-8-sig')
            self.logger.info(f"成功导出 {len(papers)} 篇论文到 {output_file}")
            
        except Exception as e:
            self.logger.error(f"导出CSV文件失败: {e}")
    
    def cleanup_old_data(self, days: int = 30):
        """
        清理旧数据
        
        Args:
            days: 保留最近多少天的数据
        """
        cutoff_date = (datetime.now() - pd.Timedelta(days=days)).isoformat()
        
        # 清理下载历史
        original_count = len(self.download_history)
        self.download_history = [
            entry for entry in self.download_history 
            if entry["timestamp"] >= cutoff_date
        ]
        
        cleaned_count = original_count - len(self.download_history)
        
        if cleaned_count > 0:
            # 保存清理后的数据
            try:
                with open(self.download_log, 'w', encoding='utf-8') as f:
                    json.dump(self.download_history, f, ensure_ascii=False, indent=2)
                
                self.logger.info(f"清理了 {cleaned_count} 条旧的下载记录")
            except Exception as e:
                self.logger.error(f"保存清理后的数据失败: {e}")
    
    def deduplicate_papers(self) -> int:
        """
        去重论文数据
        
        Returns:
            删除的重复论文数量
        """
        original_count = len(self.papers_data)
        
        # 使用PMID去重
        seen_pmids = set()
        unique_papers = []
        
        for paper in self.papers_data:
            pmid = paper["pmid"]
            if pmid not in seen_pmids:
                seen_pmids.add(pmid)
                unique_papers.append(paper)
        
        self.papers_data = unique_papers
        duplicates_removed = original_count - len(unique_papers)
        
        if duplicates_removed > 0:
            self._save_papers_to_files()
            self.logger.info(f"删除了 {duplicates_removed} 篇重复论文")
        
        return duplicates_removed