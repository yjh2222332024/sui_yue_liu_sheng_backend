# Go 后端 Dockerfile - 多阶段构建
FROM golang:1.24-bullseye AS builder

WORKDIR /app

# 启用 CGO 用于 SQLite，并设置国内代理加速下载
ENV CGO_ENABLED=1
ENV GOOS=linux
ENV GOARCH=amd64
ENV GOPROXY=https://goproxy.cn,direct

# 复制依赖文件并下载
COPY go.mod go.sum ./
RUN go mod download

# 复制源代码并编译
COPY . .
RUN CGO_ENABLED=1 GOOS=linux GOARCH=amd64 go build -a -ldflags="-s -w" -o main cmd/api/main.go

# 运行阶段 - 使用 Debian 基础镜像以兼容 glibc
FROM debian:bullseye-slim

WORKDIR /app

# 更换 Debian 源为清华源并安装运行时依赖
RUN sed -i 's/deb.debian.org/mirrors.tuna.tsinghua.edu.cn/g' /etc/apt/sources.list && \
    sed -i 's/security.debian.org/mirrors.tuna.tsinghua.edu.cn/g' /etc/apt/sources.list && \
    apt-get update && apt-get install -y \
    ca-certificates \
    sqlite3 \
    curl \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# 从编译阶段复制二进制文件
COPY --from=builder /app/main .

# 复制 H5 静态文件（需要先在本地编译）
COPY static ./static

# 暴露端口 (与 config.go 一致)
EXPOSE 8081

# 健康检查
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:${PORT:-8081}/health || exit 1

# 启动命令
CMD ["./main"]