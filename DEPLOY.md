# 服务器部署指南

本指南介绍如何通过git在Linux服务器上部署PubMed Phage Paper Crawler。

## 快速部署

### 1. 服务器要求
- Ubuntu 18.04+ 或 Debian 10+
- Python 3.8+
- Git
- 至少1GB内存和5GB磁盘空间

### 2. 部署步骤

```bash
# 1. 克隆或上传项目到服务器
git clone <your-git-repository-url> phage_crawler
cd phage_crawler

# 2. 运行部署脚本
chmod +x deploy.sh
./deploy.sh

# 3. 编辑配置文件
nano config.yaml
# 重要：请设置你的邮箱地址用于NCBI API访问

# 4. 测试运行
./venv/bin/python main.py
```

### 3. 配置说明

编辑 `config.yaml` 文件：

```yaml
# 必须设置的项目
api:
  email: "your.email@example.com"  # 必须设置！

# 可选调整的项目
search:
  keywords: ["phage", "bacteriophage", "phage therapy"]
  max_results: 100
  
download:
  max_concurrent: 5
  delay_between_requests: 1.0
```

## 运行方式

### 手动运行
```bash
cd ~/phage_crawler
./venv/bin/python main.py
```

### 后台运行
```bash
cd ~/phage_crawler
nohup ./venv/bin/python main.py > logs/app.log 2>&1 &
```

### 定时任务（推荐）
部署脚本会自动设置cron任务，每天凌晨2点运行：
```bash
# 查看定时任务
crontab -l

# 手动编辑定时任务
crontab -e
```

### systemd服务（可选）
如果在部署时选择了创建systemd服务：
```bash
# 启动服务
sudo systemctl start phage-crawler

# 查看状态
sudo systemctl status phage-crawler

# 查看日志
sudo journalctl -u phage-crawler -f

# 停止服务
sudo systemctl stop phage-crawler
```

## 日志和监控

### 查看运行日志
```bash
# 查看所有日志
tail -f ~/phage_crawler/logs/*.log

# 查看定时任务日志
tail -f ~/phage_crawler/logs/cron.log

# 查看主程序日志
tail -f ~/phage_crawler/logs/phage_crawler_*.log
```

### 监控数据
```bash
# 查看下载的论文
ls -la ~/phage_crawler/downloads/

# 查看元数据
cat ~/phage_crawler/data/papers.csv
```

## 更新代码

```bash
cd ~/phage_crawler
git pull origin main
# 如果有新的依赖，重新安装
./venv/bin/pip install -r requirements.txt
```

## 故障排除

### 常见问题

1. **Python版本过低**
   ```bash
   python3 --version  # 确保是3.8+
   ```

2. **依赖包安装失败**
   ```bash
   # 更新pip
   ./venv/bin/pip install --upgrade pip
   # 重新安装依赖
   ./venv/bin/pip install -r requirements.txt
   ```

3. **权限问题**
   ```bash
   # 确保脚本有执行权限
   chmod +x deploy.sh
   chmod +x main.py
   ```

4. **网络连接问题**
   - 确保服务器可以访问pubmed.ncbi.nlm.nih.gov
   - 检查防火墙设置

5. **磁盘空间不足**
   ```bash
   # 清理旧的日志和下载文件
   find ~/phage_crawler/logs -name "*.log" -mtime +30 -delete
   ```

### 性能优化

1. **调整并发数**
   - 编辑 `config.yaml` 中的 `max_concurrent` 参数
   - 建议值：2-10，根据服务器性能调整

2. **调整请求频率**
   - 编辑 `delay_between_requests` 参数
   - 建议值：0.5-2.0秒，避免被API限制

3. **定期清理**
   ```bash
   # 添加清理脚本到cron
   0 3 * * 0 find ~/phage_crawler/logs -name "*.log" -mtime +30 -delete
   ```

## 安全建议

1. **使用普通用户运行**（不要用root）
2. **定期备份数据**
   ```bash
   tar -czf phage_backup_$(date +%Y%m%d).tar.gz ~/phage_crawler/data/
   ```
3. **监控磁盘使用**
4. **定期更新系统和依赖包**

## 联系和支持

如果遇到问题，请检查：
1. 日志文件中的错误信息
2. 网络连接状态
3. 系统资源使用情况

更多信息请参考项目README.md文件。