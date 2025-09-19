# PubMed Phage Paper Crawler

一个用于自动搜索和下载PubMed中与噬菌体(phage)相关论文的爬虫工具。

## 功能特性

- 自动搜索PubMed数据库中与噬菌体相关的论文
- 下载可获取的PDF论文文件
- 保存论文元数据（标题、作者、摘要、发表日期等）
- 支持批量下载和断点续传
- 详细的日志记录和错误处理

## 项目结构

```
PhageDownload/
├── src/
│   ├── __init__.py
│   ├── pubmed_searcher.py     # PubMed搜索功能
│   ├── paper_downloader.py    # 论文下载功能
│   ├── data_manager.py        # 数据管理
│   └── config.py             # 配置管理
├── data/                     # 存储元数据
├── downloads/               # 存储下载的PDF文件
├── logs/                   # 日志文件
├── config.yaml            # 配置文件
├── requirements.txt       # Python依赖
├── main.py               # 主程序入口
└── README.md            # 说明文档
```

## 安装和使用

### 环境要求

- Python 3.8+
- Linux服务器（推荐Ubuntu 20.04+）

### 快速部署

1. 克隆项目到服务器：
   ```bash
   git clone <your-repository-url> phage_crawler
   cd phage_crawler
   ```

2. 运行部署脚本：
   ```bash
   chmod +x deploy.sh
   ./deploy.sh
   ```

3. 配置邮箱（必须）：
   ```bash
   nano config.yaml
   # 设置 api.email 为你的邮箱地址
   ```

4. 测试运行：
   ```bash
   ./venv/bin/python main.py
   ```

详细部署说明请参考 [DEPLOY.md](DEPLOY.md)

### 使用方法

1. **配置搜索参数**（编辑config.yaml）
2. **运行爬虫**：
   ```bash
   cd ~/phage_crawler
   ./venv/bin/python main.py
   ```
3. **后台运行**：
   ```bash
   nohup ./venv/bin/python main.py > logs/app.log 2>&1 &
   ```
4. **查看结果**：
   - 下载的PDF：`downloads/` 目录
   - 论文元数据：`data/papers.csv` 和 `data/papers.json`
   - 运行日志：`logs/` 目录

### 配置说明

在 `config.yaml` 中可以配置：
- **搜索关键词**：默认包含phage相关术语
- **下载数量限制**：每次运行的最大下载数
- **邮箱地址**：用于NCBI API访问（必须设置）
- **输出目录**：数据和下载文件的存储位置
- **日志级别**：DEBUG/INFO/WARNING/ERROR
- **并发设置**：下载的并发数和延迟时间

### 定时运行

部署脚本会自动设置定时任务，每天凌晨2点自动运行：
```bash
# 查看定时任务
crontab -l

# 手动编辑定时任务时间
crontab -e
```

## 注意事项

- **必须设置邮箱**：首次运行前请在config.yaml中设置邮箱地址
- **遵守使用条款**：请遵守PubMed和PMC的使用条款和访问频率限制
- **版权尊重**：仅下载开放获取的论文，尊重版权
- **服务器友好**：建议使用定时任务在非高峰时间运行
- **定期维护**：定期清理日志文件和检查磁盘空间

## 更新项目

```bash
cd ~/phage_crawler
git pull origin main
# 如果有新依赖，重新安装
./venv/bin/pip install -r requirements.txt
```

## 故障排除

详细的故障排除指南请参考 [DEPLOY.md](DEPLOY.md) 文件。

## 许可证

本项目仅供学术研究使用。