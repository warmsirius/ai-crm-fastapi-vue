# frontend（Vue3 SPA + better-auth Node 统一入口）

## 结构

- `src/`：Vue3 + TS（严格模式）+ Vite + TDesign Vue Next + Tailwind CSS v4（`@tailwindcss/vite`，无 PostCSS / v3 配置）。
- `server/`：Node 22 统一入口进程（**非独立认证服务**）：托管 `dist/` 静态资源（SPA fallback）、`/api/auth/*`（better-auth）、`/api/v1/*` 反代 → `BACKEND_URL`（默认 `http://localhost:8000`）。
- `better-auth.sql`：better-auth 自有表的建表 SQL 留档（由 `@better-auth/cli migrate` 生成库后 `pg_dump --schema-only` 导出，含 user/session/account/verification/jwks 五表）。

## 环境变量

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `DATABASE_URL` | `postgresql://crm:crm@localhost:5432/crm` | better-auth 会话库（与业务库共用 PostgreSQL 实例，表名不冲突） |
| `BETTER_AUTH_URL` | `http://localhost:3000` | 认证 baseURL（生产必配，影响 OAuth 回调与 JWT iss/aud） |
| `BETTER_AUTH_SECRET` | 开发占位值 | 生产必配 |
| `BACKEND_URL` | `http://localhost:8000` | FastAPI 业务后端 |
| `PORT` | `3000` | 统一入口监听端口 |
| `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` | 未设 | 均设置才注册 Google provider |
| `WECHAT_CLIENT_ID` / `WECHAT_CLIENT_SECRET` | 未设 | 均设置才注册微信网站应用 provider |

## 本地开发

```bash
npm install
npm run dev        # Vite (5173)，/api 代理到 localhost:3000
npm run server     # Node 统一入口 (3000)，即 tsx server/index.ts
npm run build      # vue-tsc 类型检查 + vite build
```

## 首次启动（含 Docker 运行前）必须执行的 better-auth 建表

Dockerfile **不包含**建表步骤；启动 server 前先对 `DATABASE_URL` 指向的库执行迁移：

```bash
# 方式一：CLI 直接迁移（推荐）
DATABASE_URL=postgresql://crm:crm@localhost:5432/crm \
  npx @better-auth/cli migrate --config server/auth.ts -y

# 方式二：psql 执行留档 SQL
psql $DATABASE_URL -f better-auth.sql
```

## 内置管理员

`server/index.ts` 启动时幂等引导（已存在则跳过）：
`admin@crm.local` / `Admin@123456`（名称：超级管理员）。
