# Implementation Plan: 企业级 CRM 后台管理框架（登录 + 系统管理）

**Branch**: `001-crm-admin-framework` | **Date**: 2026-12-05 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-crm-admin-framework/spec.md`

## Summary

企业级后台管理框架：三类登录（邮箱密码 / Google 邮箱 / 微信扫码）→ JWT 会话 → 「左侧菜单栏 + 右侧内容区」主框架 → 系统管理五个子模块（用户/菜单/权限/角色/字典），RBAC（用户→角色→权限点）驱动菜单与功能可见性。技术方案：Vue3 + TS + TDesign + Tailwind v4 前端，**better-auth 集成于前端应用 Node 服务端**（托管静态资源 + `/api/auth/*`，平台参数环境变量静态配置，JWT 插件 + JWKS）；FastAPI + SQLAlchemy 2.x async + uv 后端验签并提供全部业务 API；PostgreSQL + Redis；docker-compose 四服务编排。

## Technical Context

**Language/Version**: 前端 TypeScript 5.x（Vite 构建 + Node 22 服务端进程托管 better-auth 1.7.29）；后端 Python ≥3.12 + FastAPI 0.165.x

**Primary Dependencies**: TDesign Vue Next 1.21.0、Tailwind CSS 4.3.5（@tailwindcss/vite）、better-auth 1.7.29、Authlib（不需要——OAuth 由 better-auth 承担）、SQLAlchemy 2.1.x（asyncio + asyncpg 0.32）、Alembic（async 模板）、pydantic-settings、redis-py

**Storage**: PostgreSQL 18（业务库，snake_case）+ Redis 8（state/黑名单等轻量用途）

**Testing**: 前端 Vitest + 组件冒烟；后端 pytest + pytest-asyncio + httpx（接口全覆盖 + e2e，覆盖率 ≥80%，宪法 VII）

**Target Platform**: Linux 服务器（Docker），桌面浏览器（Chrome/Edge/Firefox 现代版本）

**Project Type**: web（frontend 含 better-auth 认证端 + backend 双服务）

**Performance Goals**: 列表页 2 秒内加载（SC-006：1000 用户 / 100 角色 / 500 权限点 / 200 菜单项规模）

**Constraints**: JWT 验签经 JWKS（EdDSA）；camelCase JSON / snake_case DB（宪法 V）；统一错误信封（宪法 VI）

**Scale/Scope**: 单租户、中文界面；6 个用户故事、30 条功能需求、约 25 个 REST 端点

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 原则 | 状态 | 依据 |
|------|------|------|
| I. MVP / YAGNI | ✅ | 无「为未来预留」的抽象层；Redis 仅登记必要用途；数据权限等明确排除 |
| II. 开闭原则 | ✅ | 新管理模块 = 新 router/service/models 目录，不改动既有模块 |
| III. DRY / SRP | ✅ | 统一响应信封、统一分页、统一权限校验依赖各抽取一次；service 与 router 分文件 |
| IV. 职责分离 | ✅ | 业务逻辑在 services，不 import FastAPI；DB 访问经 SQLAlchemy 会话注入 |
| V. 命名规范 | ✅ | API camelCase / DB snake_case 已写入契约与数据模型 |
| VI. 防御性错误处理 | ✅ | 契约规定禁止静默失败；统一错误码表（api.md） |
| VII. 可测试性 | ✅ | JWKS/DB/Redis 均可 Mock（依赖注入）；接口测试 + e2e 纳入计划 |
| VIII. 中文产出 | ✅ | 全部规格与设计文档中文 |
| IX. AI 协作 | ✅ | 技术栈完全来自用户指定 + 已裁决澄清（better-auth 冲突经用户裁决解决，登录管理模块删除）；无擅自引入依赖 |

**Phase 1 复核**：设计产物（data-model / contracts / quickstart）未引入违宪内容；better-auth 集成于前端应用 Node 服务端（用户裁决，无需独立服务）。**通过**。

## Project Structure

### Documentation (this feature)

```text
specs/001-crm-admin-framework/
├── plan.md              # 本文件
├── research.md          # Phase 0 输出（技术决策）
├── data-model.md        # Phase 1 输出（实体与校验规则）
├── contracts/api.md     # Phase 1 输出（REST 契约 + 统一信封/错误码）
├── quickstart.md        # Phase 1 输出（端到端验证指南）
└── tasks.md             # Phase 2 输出（/speckit.tasks 生成，暂无）
```

### Source Code (repository root)

```text
frontend/                      # Vue3 + TS + Vite SPA + better-auth Node 服务端
├── src/                       # 前端 SPA 源码
│   ├── api/                   # 契约对应的请求封装（按模块分文件）
│   ├── stores/                # 会话/菜单/权限状态
│   ├── router/                # 路由守卫（未登录拦截 FR-002）+ 菜单驱动路由
│   ├── layouts/               # 主框架：左侧菜单 + 右侧内容区
│   ├── views/
│   │   ├── login/             # 密码 / Google / 微信扫码登录页
│   │   └── system/            # user / menu / permission / role / dict 五模块
│   └── components/            # 通用表格/表单/确认弹窗封装
├── server/                    # Node 22 服务端：托管 dist 静态资源 + better-auth（Hono/Express）
│   ├── auth.ts                # better-auth 实例：emailPassword + google + wechat + JWT 插件
│   └── index.ts               # 静态托管 + /api/auth/* + 反代 /api/v1 → backend
├── tests/                     # Vitest
├── Dockerfile                 # node 构建 → Node 进程运行 server/
├── package.json
└── vite.config.ts

backend/                       # FastAPI 业务后端（uv 管理）
├── src/
│   ├── models/                # SQLAlchemy 实体（data-model.md 一一对应）
│   ├── schemas/               # pydantic 请求/响应（camelCase 别名）
│   ├── services/              # 业务逻辑（不 import FastAPI）
│   ├── api/                   # 路由层（contracts/api.md 一一对应）+ 依赖注入
│   ├── core/                  # 配置、JWKS 验签、统一信封/异常、权限校验依赖
│   └── db/                    # engine/session/base
├── alembic/                   # async 迁移
├── tests/                     # pytest：unit / contract / e2e
├── pyproject.toml + uv.lock
└── Dockerfile

docker-compose.yml             # frontend（含 better-auth）/ backend / postgres / redis
.pre-commit-config.yaml        # 前端 lint+format；后端 black+ruff；测试门禁
```

**Structure Decision**: 双服务分仓目录（frontend/backend）+ 单 docker-compose 编排。better-auth 因需 Node 运行时集成于 frontend 的 Node 服务端进程（用户裁决，不设独立认证服务）：同一进程托管 SPA 静态资源、`/api/auth/*` 并反代 `/api/v1` → backend，浏览器端无跨域。

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| （已清除）原「独立 Node 认证服务」条目 | 用户裁决 better-auth 集成于前端应用 Node 服务端，双服务即满足 | 独立服务已删除；FastAPI 内自研 OAuth 亦被否决（用户指定 better-auth） |
