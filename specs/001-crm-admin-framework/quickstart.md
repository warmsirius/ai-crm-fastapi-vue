# Quickstart: 端到端验证指南

**Feature**: [spec.md](./spec.md) | **契约**: [contracts/api.md](./contracts/api.md) | **数据模型**: [data-model.md](./data-model.md)

> 本文件是验证/运行指南；实现细节与代码见 tasks.md 与实现阶段。

## 前置条件

- Docker + docker compose v2
- 需可用的 OAuth 凭证（第三方登录验证项；无凭证时跳过对应项，不阻塞其他验证）：
  - Google Cloud Console「Web」OAuth 客户端（client_id/secret），重定向 URI 含 `http://localhost/api/auth/callback/google`
  - 微信开放平台「网站应用」（已过审企业资质；无真沙箱，本地仅验证「未启用则不显示」）
- `.env`：数据库/Redis 连接、JWT 相关、`GOOGLE_CLIENT_ID/SECRET`、`WECHAT_CLIENT_ID/SECRET`、better-auth `baseURL`

## 启动

```bash
docker compose up -d --build          # 四服务：frontend（含 better-auth）/backend/postgres/redis
docker compose ps                     # 全部 healthy 后继续
```

首次启动自动执行 Alembic 迁移并写入内置数据（超级管理员、系统管理菜单树，见 data-model.md「初始化数据」）。

访问 `http://localhost/` → 应显示登录页。

## 验证场景（对应规格验收）

### 1. 登录与主框架（US1，P1）

1. `POST /api/v1/auth/login/password`（内置超管账号）→ 返回 `accessToken` 与用户信息；错误密码 → 40001 且提示不区分账号/密码错误
2. 浏览器登录成功 → 左侧「系统管理」一级菜单，展开可见五个子菜单；右侧内容区随点击切换、菜单高亮
3. 退出后直接访问任一管理页地址 → 重定向回登录页（FR-002）
4. 会话过期后访问 → 40102 → 重新登录回到原目标页（FR-003）

### 2~5. 五个管理模块（US2~US6）

按契约逐模块验证核心闭环，任一失败即记录：

| 模块 | 最小闭环 |
|------|----------|
| 用户管理 | 建号 → 用初始密码登录成功 → 停用后立即无法登录 → 分配角色 |
| 角色管理 | 建角色 → 绑定权限点 → 分配用户 → 用户界面权限随之变化；删被占用角色 → 40902 |
| 权限管理 | 建权限点（menu/button/api）→ 重复编码 → 40901 → 解绑后相关界面隐藏 |
| 菜单管理 | 新增二级菜单并排序 → 侧边栏即时体现 → 删有子菜单的父菜单 → 40902 |
| 字典管理 | 建类型+字典项 → 业务表单下拉出现 → 停用后新建不可选、历史显示正常 |

### 6. 第三方登录（US7，P2；需 OAuth 凭证）

1. `GET /api/v1/auth/methods` → 返回按环境配置启用的方式
2. Google：登录页点 Google → 完成授权 → 自动建号进入系统；`GET /api/v1/auth/me` 可见该用户与权限
3. 同一 Google 账号再次登录 → 进入原账号（不重复建号）；绑定标识冲突场景 → 40901
4. 未配置的平台：登录页无入口；直接调 `/api/v1/auth/oauth/{provider}/login` → 42201（FR-029）
5. 三种登录方式取得的 JWT 均可通过同一受保护接口校验（FR-030）

### 7. 安全与越权抽查

- 无权限用户调用管理员接口 → 40301；未带凭证 → 40101
- 篡改 JWT（改 payload 不重签）→ 40101（JWKS 验签生效）

## 测试命令

```bash
docker compose exec backend   uv run pytest --cov=src --cov-report=term    # 覆盖率 ≥80%（宪法 VII）
docker compose exec frontend  npm run test
```

## 通过标准

规格中 SC-001~SC-007 全部可复现；契约错误码行为与 api.md 一致；无静默失败（每个写操作有明确反馈）。
