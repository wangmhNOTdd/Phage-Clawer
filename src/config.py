"""
配置管理模块
处理配置文件的加载和验证
"""
import os
import yaml
import logging
from typing import Dict, Any, List
from pathlib import Path

class Config:
    """配置管理类"""
    
    def __init__(self, config_path: str = "./config.yaml"):
        """
        初始化配置
        
        Args:
            config_path: 配置文件路径
        """
        self.config_path = Path(config_path)
        self._config = self._load_config()
        self._validate_config()
        
    def _load_config(self) -> Dict[str, Any]:
        """加载配置文件"""
        try:
            if not self.config_path.exists():
                raise FileNotFoundError(f"配置文件不存在: {self.config_path}")
                
            with open(self.config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
                
            return config
            
        except Exception as e:
            logging.error(f"加载配置文件失败: {e}")
            return self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """获取默认配置"""
        return {
            "search": {
                "keywords": ["phage", "bacteriophage"],
                "max_results": 100,
                "date_range": {"start": "2020/01/01", "end": ""}
            },
            "download": {
                "max_concurrent": 5,
                "retry_attempts": 3,
                "delay_between_requests": 1.0
            },
            "output": {
                "download_dir": "./downloads",
                "data_dir": "./data",
                "logs_dir": "./logs"
            },
            "logging": {
                "level": "INFO",
                "max_file_size": "10MB",
                "backup_count": 5
            },
            "api": {
                "email": "",
                "api_key": "",
                "base_delay": 0.5
            }
        }
    
    def _validate_config(self):
        """验证配置的有效性"""
        required_sections = ["search", "download", "output", "logging", "api"]
        
        for section in required_sections:
            if section not in self._config:
                logging.warning(f"配置文件缺少section: {section}")
                self._config[section] = self._get_default_config()[section]
        
        # 创建必要的目录
        for dir_key in ["download_dir", "data_dir", "logs_dir"]:
            dir_path = Path(self._config["output"][dir_key])
            dir_path.mkdir(parents=True, exist_ok=True)
    
    @property
    def search_keywords(self) -> List[str]:
        """获取搜索关键词"""
        return self._config["search"]["keywords"]
    
    @property
    def max_results(self) -> int:
        """获取最大搜索结果数"""
        return self._config["search"]["max_results"]
    
    @property
    def date_range(self) -> Dict[str, str]:
        """获取日期范围"""
        return self._config["search"]["date_range"]
    
    @property
    def max_concurrent(self) -> int:
        """获取最大并发数"""
        return self._config["download"]["max_concurrent"]
    
    @property
    def retry_attempts(self) -> int:
        """获取重试次数"""
        return self._config["download"]["retry_attempts"]
    
    @property
    def delay_between_requests(self) -> float:
        """获取请求间隔"""
        return self._config["download"]["delay_between_requests"]
    
    @property
    def download_dir(self) -> Path:
        """获取下载目录"""
        return Path(self._config["output"]["download_dir"])
    
    @property
    def data_dir(self) -> Path:
        """获取数据目录"""
        return Path(self._config["output"]["data_dir"])
    
    @property
    def logs_dir(self) -> Path:
        """获取日志目录"""
        return Path(self._config["output"]["logs_dir"])
    
    @property
    def log_level(self) -> str:
        """获取日志级别"""
        return self._config["logging"]["level"]
    
    @property
    def email(self) -> str:
        """获取邮箱"""
        return self._config["api"]["email"]
    
    @property
    def api_key(self) -> str:
        """获取API密钥"""
        return self._config["api"]["api_key"]
    
    @property
    def base_delay(self) -> float:
        """获取基础延迟"""
        return self._config["api"]["base_delay"]
    
    def get(self, key: str, default=None):
        """获取配置项"""
        keys = key.split('.')
        value = self._config
        
        try:
            for k in keys:
                value = value[k]
            return value
        except (KeyError, TypeError):
            return default