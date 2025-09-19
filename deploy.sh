#!/bin/bash

# PubMed Phage Paper Crawler 简化部署脚本
# 适用于Ubuntu/Debian Linux系统
# 通过git部署，无需Docker

set -e  # 遇到错误时停止执行

echo "======================================"
echo "PubMed Phage Paper Crawler 简化部署"
echo "======================================"

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 日志函数
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查是否为root用户
check_root() {
    if [[ $EUID -eq 0 ]]; then
        log_warn "检测到root用户，建议使用普通用户运行此脚本"
        read -p "是否继续? (y/N): " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            exit 1
        fi
    fi
}

# 检查系统类型
check_system() {
    if [[ ! -f /etc/os-release ]]; then
        log_error "无法检测系统类型"
        exit 1
    fi
    
    . /etc/os-release
    log_info "检测到系统: $PRETTY_NAME"
    
    if [[ $ID != "ubuntu" && $ID != "debian" ]]; then
        log_warn "此脚本主要针对Ubuntu/Debian系统，其他系统可能需要手动调整"
    fi
}

# 更新系统包
update_system() {
    log_info "更新系统包..."
    sudo apt update
    sudo apt upgrade -y
}

# 安装Python 3.8+
install_python() {
    log_info "检查Python版本..."
    
    if command -v python3 &> /dev/null; then
        python_version=$(python3 --version | cut -d' ' -f2)
        major_version=$(echo $python_version | cut -d'.' -f1)
        minor_version=$(echo $python_version | cut -d'.' -f2)
        
        if [[ $major_version -eq 3 && $minor_version -ge 8 ]]; then
            log_info "Python版本满足要求: $python_version"
        else
            log_warn "Python版本过低: $python_version，需要3.8+"
            install_python_38
        fi
    else
        log_info "Python3未安装，开始安装..."
        install_python_38
    fi
}

install_python_38() {
    log_info "安装Python 3.8+..."
    sudo apt install -y software-properties-common
    sudo add-apt-repository -y ppa:deadsnakes/ppa
    sudo apt update
    sudo apt install -y python3.8 python3.8-venv python3.8-dev python3-pip
    
    # 创建符号链接
    if [[ ! -f /usr/bin/python3 ]]; then
        sudo ln -s /usr/bin/python3.8 /usr/bin/python3
    fi
}

# 安装系统依赖
install_system_deps() {
    log_info "安装系统依赖..."
    sudo apt install -y \
        curl \
        wget \
        git \
        build-essential \
        libssl-dev \
        libffi-dev \
        libxml2-dev \
        libxslt1-dev \
        zlib1g-dev \
        libjpeg-dev \
        libpng-dev
}

# 创建项目目录和用户
setup_project() {
    PROJECT_DIR="$HOME/phage_crawler"
    
    log_info "设置项目目录: $PROJECT_DIR"
    
    # 创建项目目录（如果不存在）
    mkdir -p $PROJECT_DIR
    
    # 如果当前目录不是项目目录，复制文件
    if [[ "$PWD" != "$PROJECT_DIR" ]]; then
        log_info "复制项目文件到 $PROJECT_DIR"
        cp -r ./* $PROJECT_DIR/ 2>/dev/null || true
        cd $PROJECT_DIR
    fi
    
    echo "PROJECT_DIR=$PROJECT_DIR" > /tmp/deploy_vars
}

# 创建虚拟环境并安装依赖
setup_virtualenv() {
    source /tmp/deploy_vars
    
    log_info "创建Python虚拟环境..."
    python3 -m venv $PROJECT_DIR/venv
    
    log_info "安装Python依赖..."
    $PROJECT_DIR/venv/bin/pip install --upgrade pip
    $PROJECT_DIR/venv/bin/pip install -r $PROJECT_DIR/requirements.txt
}

# 配置systemd服务（可选）
setup_systemd_service() {
    source /tmp/deploy_vars
    
    log_info "是否创建systemd服务？"
    read -p "创建systemd服务需要sudo权限 (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        log_info "跳过systemd服务创建"
        return
    fi
    
    log_info "创建systemd服务..."
    
    cat << EOF | sudo tee /etc/systemd/system/phage-crawler.service
[Unit]
Description=PubMed Phage Paper Crawler
After=network.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$PROJECT_DIR
Environment=PATH=$PROJECT_DIR/venv/bin
ExecStart=$PROJECT_DIR/venv/bin/python $PROJECT_DIR/main.py
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

    sudo systemctl daemon-reload
    sudo systemctl enable phage-crawler.service
    log_info "systemd服务已创建并启用"
}

# 创建定时任务
setup_cron() {
    source /tmp/deploy_vars
    
    log_info "设置定时任务..."
    
    # 创建定时脚本
    cat << EOF > $PROJECT_DIR/run_crawler.sh
#!/bin/bash
cd $PROJECT_DIR
$PROJECT_DIR/venv/bin/python main.py >> $PROJECT_DIR/logs/cron.log 2>&1
EOF
    
    chmod +x $PROJECT_DIR/run_crawler.sh
    
    # 添加到crontab（每天凌晨2点运行）
    (crontab -l 2>/dev/null; echo "0 2 * * * $PROJECT_DIR/run_crawler.sh") | crontab -
    
    log_info "定时任务已设置：每天凌晨2点自动运行"
}

# 配置日志轮转（可选）
setup_logrotate() {
    source /tmp/deploy_vars
    
    log_info "是否配置日志轮转？"
    read -p "配置日志轮转需要sudo权限 (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        log_info "跳过日志轮转配置"
        return
    fi
    
    log_info "配置日志轮转..."
    
    cat << EOF | sudo tee /etc/logrotate.d/phage-crawler
$PROJECT_DIR/logs/*.log {
    daily
    rotate 30
    compress
    delaycompress
    missingok
    notifempty
    create 644 $USER $USER
}
EOF
}

# 创建配置文件
setup_config() {
    source /tmp/deploy_vars
    
    log_info "配置应用程序..."
    
    # 确保目录存在
    mkdir -p $PROJECT_DIR/{data,downloads,logs}
    
    # 如果config.yaml不存在，提示用户编辑
    if [[ ! -f $PROJECT_DIR/config.yaml ]]; then
        log_warn "请根据需要编辑配置文件 $PROJECT_DIR/config.yaml"
        log_warn "特别是需要设置邮箱地址用于API访问"
    fi
}

# 安全配置
setup_security() {
    source /tmp/deploy_vars
    
    log_info "配置安全设置..."
    
    # 设置文件权限
    chmod +x $PROJECT_DIR/main.py
    chmod +x $PROJECT_DIR/run_crawler.sh
    
    log_info "文件权限已设置"
}

# 验证安装
verify_installation() {
    source /tmp/deploy_vars
    
    log_info "验证安装..."
    
    # 测试Python环境
    if $PROJECT_DIR/venv/bin/python -c "import sys; print(f'Python {sys.version}')" &> /dev/null; then
        log_info "✓ Python环境正常"
    else
        log_error "✗ Python环境有问题"
        return 1
    fi
    
    # 测试依赖包
    if $PROJECT_DIR/venv/bin/python -c "import requests, Bio, yaml, pandas" &> /dev/null; then
        log_info "✓ Python依赖包正常"
    else
        log_error "✗ Python依赖包有问题"
        return 1
    fi
    
    # 测试配置文件
    if [[ -f $PROJECT_DIR/config.yaml ]]; then
        log_info "✓ 配置文件存在"
    else
        log_error "✗ 配置文件不存在"
        return 1
    fi
    
    log_info "安装验证完成！"
}

# 显示使用说明
show_usage() {
    source /tmp/deploy_vars
    
    echo
    echo "======================================"
    echo "部署完成！"
    echo "======================================"
    echo
    echo "项目目录: $PROJECT_DIR"
    echo
    echo "使用说明："
    echo "1. 编辑配置文件:"
    echo "   nano $PROJECT_DIR/config.yaml"
    echo
    echo "2. 手动运行测试:"
    echo "   cd $PROJECT_DIR"
    echo "   ./venv/bin/python main.py"
    echo
    echo "3. 后台运行:"
    echo "   cd $PROJECT_DIR"
    echo "   nohup ./venv/bin/python main.py > logs/app.log 2>&1 &"
    echo
    echo "4. 查看日志:"
    echo "   tail -f $PROJECT_DIR/logs/*.log"
    echo
    echo "5. 查看定时任务:"
    echo "   crontab -l"
    echo
    echo "6. 如果设置了systemd服务:"
    echo "   sudo systemctl start phage-crawler    # 启动服务"
    echo "   sudo systemctl status phage-crawler   # 查看状态"
    echo "   sudo systemctl stop phage-crawler     # 停止服务"
    echo "   sudo journalctl -u phage-crawler -f   # 查看服务日志"
    echo
    echo "注意事项："
    echo "- 首次运行前请配置config.yaml中的邮箱地址"
    echo "- 定时任务已设置为每天凌晨2点运行"
    echo "- 可以通过 git pull 更新代码"
    echo
}

# 主函数
main() {
    log_info "开始部署 PubMed Phage Paper Crawler..."
    
    check_system
    
    # 询问是否继续
    echo
    read -p "是否继续安装? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        log_info "安装已取消"
        exit 0
    fi
    
    # 如果需要，更新系统包
    read -p "是否更新系统包? (y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        update_system
    fi
    
    install_python
    install_system_deps
    setup_project
    setup_virtualenv
    setup_config
    setup_cron
    setup_systemd_service
    setup_logrotate
    setup_security
    verify_installation
    show_usage
    
    # 清理临时文件
    rm -f /tmp/deploy_vars
    
    log_info "部署完成！"
}

# 脚本入口
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    main "$@"
fi