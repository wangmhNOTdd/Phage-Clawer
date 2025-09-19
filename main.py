#!/usr/bin/env python3
"""
PubMed Phage Paper Crawler - 主程序
自动搜索和下载PubMed中与噬菌体相关的论文
"""
import sys
import asyncio
import logging
from pathlib import Path

# 添加src目录到Python路径
sys.path.append(str(Path(__file__).parent / "src"))

from src.config import Config
from src.pubmed_searcher import PubMedSearcher
from src.paper_downloader import PaperDownloader
from src.data_manager import DataManager

def setup_logging(config: Config):
    """设置日志"""
    log_level = getattr(logging, config.log_level.upper(), logging.INFO)
    
    # 创建日志格式
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # 控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)
    
    # 文件处理器
    from datetime import datetime
    log_file = config.logs_dir / f"phage_crawler_{datetime.now().strftime('%Y%m%d')}.log"
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(log_level)
    file_handler.setFormatter(formatter)
    
    # 配置根日志器
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)
    
    # 禁用一些第三方库的详细日志
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('requests').setLevel(logging.WARNING)

async def main():
    """主函数"""
    logger = None
    try:
        print("=" * 60)
        print("PubMed Phage Paper Crawler")
        print("=" * 60)
        
        # 加载配置
        config = Config()
        
        # 设置日志
        setup_logging(config)
        logger = logging.getLogger(__name__)
        
        logger.info("开始运行PubMed爬虫...")
        
        # 初始化组件
        searcher = PubMedSearcher(
            email=config.email,
            api_key=config.api_key,
            base_delay=config.base_delay
        )
        
        downloader = PaperDownloader(
            download_dir=str(config.download_dir),
            max_concurrent=config.max_concurrent,
            retry_attempts=config.retry_attempts,
            delay_between_requests=config.delay_between_requests
        )
        
        data_manager = DataManager(str(config.data_dir))
        
        # 显示配置信息
        logger.info(f"搜索关键词: {config.search_keywords}")
        logger.info(f"最大结果数: {config.max_results}")
        logger.info(f"日期范围: {config.date_range}")
        logger.info(f"下载目录: {config.download_dir}")
        
        # 步骤1: 搜索论文
        print("\\n步骤1: 搜索PubMed论文...")
        papers = searcher.search_papers(
            keywords=config.search_keywords,
            max_results=config.max_results,
            date_start=config.date_range.get("start", ""),
            date_end=config.date_range.get("end", "")
        )
        
        if not papers:
            logger.warning("没有找到相关论文")
            print("没有找到相关论文，程序退出")
            return
        
        print(f"找到 {len(papers)} 篇相关论文")
        
        # 步骤2: 保存论文元数据
        print("\\n步骤2: 保存论文元数据...")
        new_papers_count = data_manager.save_papers(papers)
        print(f"保存了 {new_papers_count} 篇新论文的元数据")
        
        # 步骤3: 下载论文PDF
        print("\\n步骤3: 下载论文PDF...")
        
        # 获取待下载的论文（排除已下载的）
        pending_papers = data_manager.get_pending_downloads()
        
        if not pending_papers:
            print("没有需要下载的新论文")
        else:
            print(f"准备下载 {len(pending_papers)} 篇论文...")
            
            # 下载论文
            download_results = await downloader.download_papers(pending_papers)
            
            # 记录下载结果
            data_manager.log_download_result(download_results)
            
            # 统计下载结果
            successful_downloads = sum(1 for result in download_results if result["success"])
            print(f"成功下载 {successful_downloads}/{len(download_results)} 篇论文")
        
        # 步骤4: 显示统计信息
        print("\\n步骤4: 统计信息")
        stats = data_manager.get_statistics()
        
        print(f"总论文数: {stats['total_papers']}")
        print(f"已下载: {stats['downloaded_papers']}")
        print(f"待下载: {stats['pending_downloads']}")
        print(f"下载成功率: {stats['download_success_rate']}%")
        
        # 显示热门期刊
        if stats['top_journals']:
            print("\\n热门期刊:")
            for journal, count in stats['top_journals'][:5]:
                print(f"  {journal}: {count} 篇")
        
        # 获取下载统计
        download_stats = downloader.get_download_statistics()
        print(f"\\n下载文件统计:")
        print(f"  文件数量: {download_stats['total_files']}")
        print(f"  总大小: {download_stats['total_size_mb']} MB")
        
        # 数据维护
        print("\\n步骤5: 数据维护...")
        duplicates_removed = data_manager.deduplicate_papers()
        if duplicates_removed > 0:
            print(f"删除了 {duplicates_removed} 篇重复论文")
        
        downloader.clean_failed_downloads()
        
        logger.info("爬虫运行完成")
        print("\\n爬虫运行完成!")
        
    except KeyboardInterrupt:
        print("\\n程序被用户中断")
        if logger:
            logger.info("程序被用户中断")
    except Exception as e:
        if logger:
            logger.error(f"程序运行出错: {e}", exc_info=True)
        print(f"程序运行出错: {e}")
        sys.exit(1)

if __name__ == "__main__":
    # 检查Python版本
    if sys.version_info < (3, 8):
        print("错误: 需要Python 3.8或更高版本")
        sys.exit(1)
    
    # 运行主程序
    asyncio.run(main())