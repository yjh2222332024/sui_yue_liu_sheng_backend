# Python AI 后端 Dockerfile for Zeabur
FROM python:3.11-slim

WORKDIR /app

# 设置环境变量避免交互式安装
ENV DEBIAN_FRONTEND=noninteractive

# 更换 apt 源为清华源，加速下载
RUN sed -i 's/deb.debian.org/mirrors.tuna.tsinghua.edu.cn/g' /etc/apt/sources.list.d/debian.sources || true
RUN sed -i 's/security.debian.org/mirrors.tuna.tsinghua.edu.cn/g' /etc/apt/sources.list.d/debian.sources || true

# 安装系统依赖 (包括 FFmpeg 和中文字体)
RUN apt-get update && apt-get install -y \
    gcc \
    curl \
    ffmpeg \
    dos2unix \
    fonts-noto-cjk \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# 复制依赖文件
COPY requirements.txt .

# 升级 pip 并使用国内镜像源安装依赖
RUN pip install --no-cache-dir --upgrade pip -i https://pypi.tuna.tsinghua.edu.cn/simple
RUN pip install --no-cache-dir -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 复制应用代码
COPY . .

# 确保脚本可执行，并修复 Windows 换行符问题
RUN dos2unix start.sh && chmod +x start.sh

# 暴露端口 (FastAPI 使用)
EXPOSE 8000

# 健康检查 (仅对 API 模式生效)
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:${PORT:-8000}/ || exit 1

# 使用启动脚本
CMD ["./start.sh"]
