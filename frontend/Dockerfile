# 构建阶段：安装依赖 + 类型检查 + 产出 dist
FROM node:22 AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

# 运行阶段：仅装生产依赖，以 Node 进程运行 server/（托管 dist + /api/auth + /api/v1 反代）
FROM node:22-slim
WORKDIR /app
ENV NODE_ENV=production
COPY package.json package-lock.json ./
RUN npm ci --omit=dev
COPY --from=build /app/dist ./dist
COPY server ./server
EXPOSE 3000
CMD ["npx", "tsx", "server/index.ts"]
