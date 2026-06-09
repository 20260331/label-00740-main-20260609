FROM python:3.11-slim

WORKDIR /app

# 安装系统依赖（合并为单层减少镜像大小）
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# 配置 pip（使用国内镜像加速，可选）
# RUN pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple

# 复制依赖文件（单独复制以利用 Docker 层缓存）
COPY requirements.txt .

# 安装 Python 依赖（使用缓存挂载加速重复构建）
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install -r requirements.txt

# 复制应用代码
COPY . .

# 创建数据目录
RUN mkdir -p /app/data

# 暴露端口
EXPOSE 8000

# 启动命令（添加 workers 提升并发性能）
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
