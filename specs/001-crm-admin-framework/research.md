# Research: 企业级 CRM 后台管理框架（登录 + 系统管理）

**Feature**: [spec.md](./spec.md) | **Branch**: `001-crm-admin-framework` | **Date**: 2026-12-05

> 版本核实于 2026-12：better-auth `1.7.29`、tdesign-vue-next `1.21.0`、tailwindcss / @tailwindcss/vite `4.3.5`、FastAPI `0.165.x`、SQLAlchemy `2.1.x`、asyncpg `0.32.0`、uv `0.13.x`、Python ≥ 3.12。

## D1. 认证架构：better-auth 集成于前端应用 + JWT/JWKS

**Decision**: 保留 better-auth，**集成于前端应用的 Node 服务端**（Express/Hono 进程：托管构建后的 SPA 静态资源 + `app.all("/api/auth/*", req => auth.handler(req))`，并反代 `/api/v1/*` → FastAPI；经用户裁决**不设独立认证服务**），启用 **JWT 插件**（`/api/auth/token` 签发 JWT、`/api/auth/jwks` 公钥端点，默认 EdDSA/Ed25519）；FastAPI 以 JWKS 验签接入（首次拉取公钥并缓存，遇未知 `kid` 再刷新）。**平台参数（Google / 微信 clientId、secret）经部署环境变量静态配置，不做后台动态配置**——「登录管理」子模块经用户裁决删除。

**Rationale**: better-auth 的社交平台配置（`socialProviders`）在服务启动时静态加载，不支持运行时改库即时生效；与动态「登录管理」天然冲突。用户裁决保留 better-auth、删除该子模块，冲突消除。JWT 插件 + JWKS 让 FastAPI 无需共享签名密钥。

**Alternatives considered**: ① Authlib 在 FastAPI 内自研全部 OAuth+JWT（技术最优、支持动态配置，但违反用户对 better-auth 的指定——被用户裁决否决）；② better-auth 独立 Node 认证微服务（原方案，后被用户裁决合并入前端应用进程——现行）；③ FastAPI Users / Keycloak（不支持微信、运维过重——均排除）。

**会话流程（端到端）**: 登录（密码 / Google / 微信，均由 better-auth 处理）→ better-auth 建立会话 → 前端经 JWT 插件 `GET /api/auth/token` 取 JWT → FastAPI 所有受保护接口 `Authorization: Bearer <jwt>`，依赖 `get_current_user` 验签（iss/aud=better-auth baseURL、exp）→ 失效返回 40101/40102。三类登录发放**同构 JWT**（FR-030）。

**用户落库职责划分**: better-auth 自有会话库可独立；**业务库的用户/角色/权限数据由 FastAPI 侧维护**：认证成功后（前端携 JWT 首次访问 `/auth/me` 时，或 backend 经 better-auth 管理端点回查）在业务库同步/创建用户与第三方绑定（Google 以 `sub`、微信以 `unionid` 为唯一标识），保证 RBAC 全在业务库。密码哈希由 better-auth 负责，业务库 `password_hash` 仅存邮箱密码用户的标识性哈希（由 backend 经认证流程写入）——实现阶段在 tasks 中细化同步点，避免双写不一致。

## D2. 微信扫码登录（网站应用微信登录）

**Decision**: 微信开放平台「网站应用」+ `qrconnect` 授权码流程，`scope=snsapi_login`；better-auth 原生 `socialProviders.wechat { clientId, clientSecret }`（1.7.29 已内置，PR #5189）。

**Rationale**: 官方流程；better-auth 已覆盖 GET 换 token 的非标准细节（appid/secret 走 query、token 响应内含 openid、无 email 需合成占位邮箱如 `{unionid}@wechat.local`）。

**Gotchas**: 需企业资质注册网站应用（审核约 2 个工作日）；授权回调域只填域名；`code` 10 分钟单次有效；以 `unionid` 为跨应用唯一标识；无真沙箱，需在真实已过审域名上测试。

## D3. Google 邮箱登录

**Decision**: better-auth `socialProviders.google { clientId, clientSecret }` + 必配 `baseURL`（缺失时回调默认 localhost → 生产报 `redirect_uri_mismatch`）；scope `openid email profile`；身份以 ID token 的 **`sub`** 为准，**禁止以 email 作身份键**（email 可变更）。

**Gotchas**: Google 重定向 URI 精确匹配；仅 openid/email/profile 无需敏感范围审核。

## D4. 前端：TDesign Vue Next + Tailwind CSS v4 并存

**Decision**: Tailwind v4 + `@tailwindcss/vite` 插件（不用 PostCSS、不留 v3 配置）；`main.ts` 中 **TDesign 样式在 Tailwind 入口之前导入**；保留 preflight 起步，出现真实冲突再按官方「禁用 preflight / 选择性导入」方案处理。

**Rationale**: v3 时代的 preflight 冲突（button 背景清空、border 清零）在 v4 已被 `@layer base` 化解——TDesign 未分层 CSS 优先于任何 layer，preflight 压不过它；反向问题是 TDesign 样式可能压过 utilities，个别工具类不生效时用 `!` 修饰或提高特异性。

## D5. 后端：FastAPI + SQLAlchemy 2.x async + uv

**Decision**: Python ≥3.12；`uv` 管理（`uv init` → `src/` 布局，提交 `uv.lock`，Docker 内 `uv sync --frozen --no-dev`）；`fastapi[standard]`、`sqlalchemy[asyncio]` + asyncpg、Alembic（async 模板）、pydantic-settings、Redis 客户端（redis-py asyncio）。

**Pattern checklist**:
- `create_async_engine("postgresql+asyncpg://…", pool_pre_ping=True)`；`async_sessionmaker(expire_on_commit=False)`（async 必须）
- `DeclarativeBase` + `MetaData(naming_convention=…)`（Alembic 自动命名稳定）
- DI：`get_session()` 每请求一个 `AsyncSession`；业务逻辑与 HTTP 层分离（宪法 IV）
- `alembic init -t async`；`env.py` 指向 `Base.metadata` 并 import 全部模型
- Redis 用途：无状态 JWT 下主要用于后续黑名单/限流；本期最小使用，避免过度设计

## D6. 部署：docker-compose

**Decision**: 四服务编排：`frontend`（**Node 22 进程（Express/Hono）：托管构建后的 SPA + better-auth `/api/auth/*`，并反代 `/api/v1` → backend**）、`backend`（python:3.13-slim + uv，入口先 `alembic upgrade head` 再 uvicorn）、`postgres`（18-alpine，卷持久化）、`redis`（8-alpine）。

**Practice**: 健康检查 + 长格式 `depends_on: {condition: service_healthy}`；不写顶层 `version:`；密钥经 `env_file` 注入，不进镜像。

## 遗留待 tasks 阶段细化（非阻塞）

- better-auth 会话库与业务库用户同步的触发时机与一致性策略（D1 已圈定方向）
- 微信占位邮箱的格式与唯一性规则
- JWT 刷新/续期策略（JWT 插件默认无 refresh；初版可凭会话在 better-auth 端续签后重取 token）
