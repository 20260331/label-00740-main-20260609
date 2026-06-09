# 构建阶段
FROM node:20-alpine AS builder

WORKDIR /app

# 复制依赖文件（单独复制以利用 Docker 层缓存）
COPY package*.json ./

# 安装依赖（使用缓存挂载加速）
RUN --mount=type=cache,target=/root/.npm \
    npm install --prefer-offline

# 复制源代码
COPY . .

# 构建生产版本
RUN npm run build

# 生产阶段（使用更小的 nginx 镜像）
FROM nginx:alpine-slim

# 复制 nginx 配置
COPY nginx.conf /etc/nginx/conf.d/default.conf

# 复制构建产物
COPY --from=builder /app/dist /usr/share/nginx/html

# 暴露端口
EXPOSE 80

# 健康检查
HEALTHCHECK --interval=30s --timeout=3s \
    CMD wget --no-verbose --tries=1 --spider http://localhost/ || exit 1

CMD ["nginx", "-g", "daemon off;"]
