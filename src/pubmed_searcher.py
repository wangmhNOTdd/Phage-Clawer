"""
PubMed搜索模块
使用Biopython和NCBI E-utilities API搜索论文
"""
import logging
import time
import requests
from typing import List, Dict, Optional, Tuple
from datetime import datetime, date
from urllib.parse import urlencode
from Bio import Entrez
import xml.etree.ElementTree as ET

class PubMedSearcher:
    """PubMed搜索器"""
    
    def __init__(self, email: str = "", api_key: str = "", base_delay: float = 0.5):
        """
        初始化搜索器
        
        Args:
            email: 用于NCBI API的邮箱
            api_key: NCBI API密钥（可选）
            base_delay: 请求间基础延迟
        """
        # 设置Entrez参数
        Entrez.email = email if email else "your.email@example.com"
        if api_key:
            Entrez.api_key = api_key
            
        self.base_delay = base_delay
        self.logger = logging.getLogger(__name__)
        
    def search_papers(self, 
                     keywords: List[str], 
                     max_results: int = 100,
                     date_start: str = "",
                     date_end: str = "") -> List[Dict]:
        """
        搜索论文
        
        Args:
            keywords: 搜索关键词列表
            max_results: 最大结果数
            date_start: 开始日期 (YYYY/MM/DD)
            date_end: 结束日期 (YYYY/MM/DD)
            
        Returns:
            论文信息列表
        """
        try:
            # 构建搜索查询
            query = self._build_query(keywords, date_start, date_end)
            self.logger.info(f"搜索查询: {query}")
            
            # 搜索论文ID
            paper_ids = self._search_pubmed_ids(query, max_results)
            self.logger.info(f"找到 {len(paper_ids)} 篇论文")
            
            if not paper_ids:
                return []
            
            # 获取论文详细信息
            papers = self._fetch_paper_details(paper_ids)
            self.logger.info(f"成功获取 {len(papers)} 篇论文的详细信息")
            
            return papers
            
        except Exception as e:
            self.logger.error(f"搜索论文时出错: {e}")
            return []
    
    def _build_query(self, keywords: List[str], date_start: str = "", date_end: str = "") -> str:
        """构建搜索查询字符串"""
        # 组合关键词
        keyword_query = " OR ".join([f'"{keyword}"[Title/Abstract]' for keyword in keywords])
        
        # 添加日期范围
        query_parts = [f"({keyword_query})"]
        
        if date_start or date_end:
            if not date_end:
                date_end = datetime.now().strftime("%Y/%m/%d")
            if not date_start:
                date_start = "1900/01/01"
                
            date_query = f'("{date_start}"[Date - Publication] : "{date_end}"[Date - Publication])'
            query_parts.append(date_query)
        
        # 只搜索期刊文章
        query_parts.append('"Journal Article"[Publication Type]')
        
        return " AND ".join(query_parts)
    
    def _search_pubmed_ids(self, query: str, max_results: int) -> List[str]:
        """搜索PubMed ID"""
        try:
            time.sleep(self.base_delay)
            
            handle = Entrez.esearch(
                db="pubmed",
                term=query,
                retmax=max_results,
                sort="relevance"
            )
            
            search_results = Entrez.read(handle)
            handle.close()
            
            return search_results["IdList"]
            
        except Exception as e:
            self.logger.error(f"搜索PubMed ID时出错: {e}")
            return []
    
    def _fetch_paper_details(self, paper_ids: List[str]) -> List[Dict]:
        """获取论文详细信息"""
        papers = []
        
        # 分批处理，避免单次请求过多
        batch_size = 20
        for i in range(0, len(paper_ids), batch_size):
            batch_ids = paper_ids[i:i + batch_size]
            
            try:
                time.sleep(self.base_delay)
                
                # 获取详细信息
                handle = Entrez.efetch(
                    db="pubmed",
                    id=",".join(batch_ids),
                    rettype="xml",
                    retmode="xml"
                )
                
                records = Entrez.read(handle)
                handle.close()
                
                # 解析记录
                for record in records["PubmedArticle"]:
                    paper_info = self._parse_paper_record(record)
                    if paper_info:
                        papers.append(paper_info)
                        
            except Exception as e:
                self.logger.error(f"获取论文详情时出错 (batch {i//batch_size + 1}): {e}")
                continue
        
        return papers
    
    def _parse_paper_record(self, record) -> Optional[Dict]:
        """解析论文记录"""
        try:
            article = record["MedlineCitation"]["Article"]
            pubmed_data = record.get("PubmedData", {})
            
            # 基本信息
            pmid = str(record["MedlineCitation"]["PMID"])
            title = str(article.get("ArticleTitle", ""))
            
            # 作者信息
            authors = []
            if "AuthorList" in article:
                for author in article["AuthorList"]:
                    if "LastName" in author and "ForeName" in author:
                        authors.append(f"{author['ForeName']} {author['LastName']}")
            
            # 期刊信息
            journal = ""
            if "Journal" in article:
                journal = str(article["Journal"].get("Title", ""))
            
            # 发表日期
            pub_date = ""
            if "Journal" in article and "JournalIssue" in article["Journal"]:
                if "PubDate" in article["Journal"]["JournalIssue"]:
                    pub_date_info = article["Journal"]["JournalIssue"]["PubDate"]
                    year = pub_date_info.get("Year", "")
                    month = pub_date_info.get("Month", "")
                    day = pub_date_info.get("Day", "")
                    pub_date = f"{year}-{month}-{day}".strip("-")
            
            # 摘要
            abstract = ""
            if "Abstract" in article and "AbstractText" in article["Abstract"]:
                abstract_parts = article["Abstract"]["AbstractText"]
                if isinstance(abstract_parts, list):
                    abstract = " ".join([str(part) for part in abstract_parts])
                else:
                    abstract = str(abstract_parts)
            
            # DOI
            doi = ""
            if "ELocationID" in article:
                for location in article["ELocationID"]:
                    if location.attributes.get("EIdType") == "doi":
                        doi = str(location)
                        break
            
            # PMC ID (如果有)
            pmc_id = ""
            if "ArticleIdList" in pubmed_data:
                for article_id in pubmed_data["ArticleIdList"]:
                    if article_id.attributes.get("IdType") == "pmc":
                        pmc_id = str(article_id)
                        break
            
            return {
                "pmid": pmid,
                "title": title,
                "authors": authors,
                "journal": journal,
                "pub_date": pub_date,
                "abstract": abstract,
                "doi": doi,
                "pmc_id": pmc_id,
                "keywords": self._extract_keywords(record),
                "search_date": datetime.now().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"解析论文记录时出错: {e}")
            return None
    
    def _extract_keywords(self, record) -> List[str]:
        """提取关键词"""
        keywords = []
        
        try:
            # 从MeSH terms中提取
            if "MeshHeadingList" in record["MedlineCitation"]:
                for mesh in record["MedlineCitation"]["MeshHeadingList"]:
                    if "DescriptorName" in mesh:
                        keywords.append(str(mesh["DescriptorName"]))
            
            # 从Keywords中提取
            article = record["MedlineCitation"]["Article"]
            if "KeywordList" in article:
                for keyword_list in article["KeywordList"]:
                    for keyword in keyword_list:
                        keywords.append(str(keyword))
                        
        except Exception as e:
            self.logger.warning(f"提取关键词时出错: {e}")
        
        return keywords
    
    def get_paper_links(self, pmid: str, pmc_id: str = "", doi: str = "") -> Dict[str, str]:
        """
        获取论文的各种链接
        
        Args:
            pmid: PubMed ID
            pmc_id: PMC ID
            doi: DOI
            
        Returns:
            包含各种链接的字典
        """
        links = {}
        
        # PubMed链接
        links["pubmed"] = f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"
        
        # PMC链接（如果有）
        if pmc_id:
            links["pmc"] = f"https://www.ncbi.nlm.nih.gov/pmc/articles/{pmc_id}/"
            links["pmc_pdf"] = f"https://www.ncbi.nlm.nih.gov/pmc/articles/{pmc_id}/pdf/"
        
        # DOI链接（如果有）
        if doi:
            links["doi"] = f"https://doi.org/{doi}"
        
        return links