# Tasks: 企业级 CRM 后台管理框架（登录 + 系统管理）

**Input**: Design documents from `/specs/001-crm-admin-framework/`

**Prerequisites**: plan.md ✅, spec.md ✅, research.md ✅, data-model.md ✅, contracts/api.md ✅

**Tests**: 宪法 VII（NON-NEGOTIABLE）要求接口全覆盖 + e2e、覆盖率 ≥80%，故各故事包含测试任务（先写、先失败）。

**Organization**: 按用户故事分组（US1~US7），每个故事可独立实现与验收。

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 可并行（不同文件、无未完成依赖）
- **[Story]**: 所属用户故事；Setup/Foundational/Polish 阶段不带
- 所有任务描述含精确文件路径

## Path Conventions

按 plan.md 双服务结构：`frontend/src/`（SPA）、`frontend/server/`（better-auth Node 服务端）、`backend/src/`；测试在 `backend/tests/`、`frontend/tests/`。

---

## Phase 1: Setup（共享基础设施）

**Purpose**: 双服务项目骨架与工具链

- [x] T001 创建双服务项目骨架：`frontend/`（含 `server/` Node 服务端目录）、`backend/` 目录结构及占位，严格按 plan.md「Source Code」树
- [x] T002 后端 uv 初始化：`backend/pyproject.toml`（fastapi[standard]、sqlalchemy[asyncio]、asyncpg、alembic、pydantic-settings、redis、httpx；dev：pytest、pytest-asyncio、ruff、black）+ `src/` 布局 + 提交 `uv.lock`（research.md D5）
- [x] T003 [P] 前端脚手架 `frontend/`：Vite + Vue3 + TS 严格模式 + TDesign Vue Next 1.21 + Tailwind 4.3（@tailwindcss/vite，不用 PostCSS/v3 配置；TDesign 样式在 Tailwind 入口之前导入——research.md D4）
- [x] T004 [P] better-auth 集成（frontend 应用内，非独立服务）：`frontend/server/`——Node 22 进程托管构建产物静态资源 + `/api/auth/*`（better-auth 1.7.29：emailPassword + socialProviders.google/wechat 读环境变量 + JWT 插件，baseURL 必配）+ 反代 `/api/v1` → backend（research.md D1/D2/D3、plan.md 结构决策）
- [x] T005 [P] 质量工具：`frontend/` ESLint+Prettier、`backend/` black+ruff、根 `.pre-commit-config.yaml`（宪法工作流）
- [x] T006 [P] 部署编排：根 `docker-compose.yml`（frontend 含 better-auth /backend/postgres/redis 四服务，healthcheck + depends_on 长格式、无顶层 version）+ 各服务 `Dockerfile`（frontend 为 node 构建后以 Node 进程运行 `server/`，research.md D6）
- [x] T007 [P] 环境样例：根 `.env.example`（DB/Redis 连接、认证 baseURL/JWKS 地址、GOOGLE/WECHAT 凭证占位）

---

## Phase 2: Foundational（阻塞前置）

**Purpose**: 全部故事共用的后端核心与前端基础设施

**⚠️ CRITICAL**: 本阶段完成前不得开始任何故事

- [x] T008 配置模块 `backend/src/core/config.py`：pydantic-settings 读 `.env`（含 better-auth baseURL 与 JWKS 地址）
- [x] T009 [P] 数据库层 `backend/src/db/`：`create_async_engine("postgresql+asyncpg://…", pool_pre_ping=True)`、`async_sessionmaker(expire_on_commit=False)`、`DeclarativeBase(MetaData(naming_convention=…))`；DI `get_session()` 每请求一会话（research.md D5）
- [x] T010 [P] 统一响应与错误 `backend/src/core/envelope.py`、`exceptions.py`：`{code,message,data}` 信封 + contracts/api.md 全量错误码表 + FastAPI 异常处理器（宪法 VI：禁静默失败）
- [x] T011 [P] Redis 客户端 `backend/src/core/redis.py`（redis-py asyncio）
- [x] T012 JWT 验签 `backend/src/core/security.py`：JWKS 公钥按 kid 拉取缓存（遇未知 kid 重拉）+ `get_current_user` Bearer 依赖（失效 → 40101/40102；contracts §鉴权约定）（依赖 T008、T010）
- [x] T013 全量实体 `backend/src/models/`（user.py、role.py、permission.py、menu.py、dict.py、user_oauth_account.py、关联表）——字段约束逐一引自 data-model.md：`User.username` 全局唯一、`User.password_hash` 可空、`Role.name`/`Role.code` 唯一、`Permission.code` 唯一且 `Permission.type` ∈ menu/button/api、`Menu.parent_id` 仅两级、`Menu.permission_id` 可空、`DictItem.code` 唯一、`UserOauthAccount(provider, open_id)` 复合唯一
- [x] T014 Alembic 初始化：`backend/alembic/`（async 模板，`env.py` 指向 `Base.metadata` 并 import 全部模型）+ 首个迁移（依赖 T013）
- [x] T015 权限依赖 `backend/src/core/deps.py`：`require_permission(code)` 权限点校验（无权限 → 40301）（依赖 T012）
- [x] T016 初始化数据 `backend/src/core/seed.py`：内置不可删超管 + 完整权限角色 + 「系统管理」一级菜单与五个二级菜单（data-model.md「初始化数据」）
- [x] T017 [P] 前端 API 层 `frontend/src/api/client.ts`：axios 实例（Bearer 注入、信封解包、40101/40102 → 跳转登录）
- [x] T018 [P] 前端会话骨架：`frontend/src/stores/auth.ts`（pinia：token/user/permissions）+ `frontend/src/router/index.ts` 路由与守卫骨架（未登录 → /login）

**Checkpoint**: 基础就绪，US1 起可按故事并行

---

## Phase 3: User Story 1 — 登录并进入主界面框架 (Priority: P1) 🎯 MVP

**Goal**: 三端点登录贯通 + 左侧菜单/右侧内容区主框架

**Independent Test**: 密码登录进入带「系统管理」五子菜单的主界面；错误凭证与未登录访问被正确拒绝（quickstart.md 场景 1）

### Tests for User Story 1

- [x] T019 [P] [US1] 接口测试 `backend/tests/api/test_auth.py`：/auth/methods、login/password 成功与失败（40001 且提示不区分账号/密码）、/auth/me、logout、无凭证 40101（contracts §1）

### Implementation for User Story 1

- [x] T020 [US1] 认证路由与服务：`backend/src/api/auth.py` + `backend/src/services/auth_service.py`——GET /auth/methods（环境配置决定）、POST /auth/login/password（经 frontend/server 内 better-auth 服务间签发同构 JWT，返回 accessToken+user）、GET /auth/me（用户 + 权限点编码集合）、POST /auth/logout
- [x] T021 [US1] 菜单可见性服务 `backend/src/services/menu_service.py`：/menus/my = 启用 ∧ 用户有权限点（FR-019），经 /auth/me 或 /menus/my 输出树
- [x] T022 [US1] 登录页 `frontend/src/views/login/index.vue`：TDesign 表单（邮箱+密码），凭证错误明确提示
- [x] T023 [US1] 主框架 `frontend/src/layouts/MainLayout.vue`：左侧菜单栏（数据来自 /menus/my）+ 右侧内容区 + 选中高亮
- [x] T024 [US1] 守卫落地 `frontend/src/router/`：未登录访问管理页 → /login；重新登录后回原目标地址（FR-002/FR-003）
- [x] T025 [US1] e2e 验证：quickstart.md 场景 1 全项通过（含 40102 过期→回原页）

**Checkpoint**: MVP 可独立演示

---

## Phase 4: User Story 2 — 用户管理 (Priority: P2)

**Goal**: 用户全生命周期：建号 → 登录 → 停用 → 分配角色 → 重置密码

**Independent Test**: 建号并用初始密码登录成功；停用后立即无法登录（quickstart.md 场景 2）

### Tests for User Story 2

- [ ] T026 [P] [US2] 接口测试 `backend/tests/api/test_users.py`：六端点、分页搜索、重复账号 40901、停用/删除自己或超管 42201（contracts §2）

### Implementation for User Story 2

- [ ] T027 [P] [US2] `frontend/src/api/user.ts`：契约对应请求封装
- [ ] T028 [US2] 用户服务与路由 `backend/src/services/user_service.py` + `backend/src/api/users.py`：列表（keyword/status 分页）、创建（`User.username` 唯一，40901）、编辑/启停（停用即拒登录）、删除（二次确认语义由前端承担；阻止删自己/超管 42201）、重置密码、角色全量设置（FR-006~FR-011）
- [ ] T029 [US2] 用户管理页 `frontend/src/views/system/user/index.vue`：表格（搜索/分页/状态开关）+ 新建/编辑弹窗 + 重置密码 + 角色分配 + 删除二次确认
- [ ] T030 [US2] e2e：建号 → 登录 → 停用 → 立即无法登录 → 启用恢复

---

## Phase 5: User Story 3 — 角色管理 (Priority: P2)

**Goal**: 角色承载权限点并分配用户，权限并集生效

**Independent Test**: 建角色 → 绑权限点 → 分配用户 → 用户界面出现对应功能（quickstart.md 场景 3）

### Tests for User Story 3

- [ ] T031 [P] [US3] 接口测试 `backend/tests/api/test_roles.py`：CRUD、name/code 重复 40901、删除被占用角色 40902、绑定/解绑权限点、并集生效（contracts §3）

### Implementation for User Story 3

- [ ] T032 [P] [US3] `frontend/src/api/role.ts`
- [ ] T033 [US3] 角色服务与路由 `backend/src/services/role_service.py` + `backend/src/api/roles.py`：CRUD/启停（`Role.name`/`Role.code` 唯一）、GET/PUT permissions 绑定、删除被 UserRole 占用 → 40902、权限并集规则（FR-012~FR-015）
- [ ] T034 [US3] 角色管理页 `frontend/src/views/system/role/index.vue`：角色表格 + 权限点绑定（按类型分组勾选）
- [ ] T035 [US3] e2e：角色绑定 → 分配用户 → 该用户可见对应菜单；全部角色回收 → 仅基础访问

---

## Phase 6: User Story 4 — 权限管理（功能权限点） (Priority: P2)

**Goal**: 细粒度权限点维护并即时影响界面

**Independent Test**: 建权限点绑定角色后用户界面出现/隐藏对应功能（quickstart.md 场景 4）

### Tests for User Story 4

- [ ] T036 [P] [US4] 接口测试 `backend/tests/api/test_permissions.py`：CRUD/启停、code 重复 40901、删除被绑定 40902（contracts §4）

### Implementation for User Story 4

- [ ] T037 [P] [US4] `frontend/src/api/permission.ts`
- [ ] T038 [US4] 权限服务与路由 `backend/src/services/permission_service.py` + `backend/src/api/permissions.py`：CRUD/启停（`Permission.type` ∈ menu/button/api；`Permission.code` 唯一 40901）、停用即时隐藏相关界面（FR-016/FR-017）、删除被 RolePermission 引用 → 40902
- [ ] T039 [US4] 权限管理页 `frontend/src/views/system/permission/index.vue`：列表（类型/状态筛选）+ 表单
- [ ] T040 [US4] e2e：停用权限点 → 相关用户界面隐藏；恢复 → 重新可见

---

## Phase 7: User Story 5 — 菜单管理 (Priority: P3)

**Goal**: 树形菜单维护驱动侧边栏，无需开发介入

**Independent Test**: 增/停菜单 → 刷新主界面侧边栏即变（quickstart.md 场景 5）

### Tests for User Story 5

- [ ] T041 [P] [US5] 接口测试 `backend/tests/api/test_menus.py`：tree/my、创建/编辑/启停/删除、层级超两限 42201、删有子菜单父级 40902（contracts §5）

### Implementation for User Story 5

- [ ] T042 [P] [US5] `frontend/src/api/menu.ts`
- [ ] T043 [US5] 菜单服务与路由 `backend/src/services/menu_service.py`（扩展 T021）+ `backend/src/api/menus.py`：全量树 / 管理用、my（复用可见性规则）、创建（`Menu.parent_id` 仅两级，超限 42201；`Menu.permission_id` 绑定权限点）、排序/启停、删除有子菜单 → 40902（FR-018~FR-020）
- [ ] T044 [US5] 菜单管理页 `frontend/src/views/system/menu/index.vue`：树形表格 + 排序/启停/绑定权限点
- [ ] T045 [US5] e2e：新增二级菜单并排序 → 侧边栏即时体现（SC-004）；无权限菜单直访地址被拒

---

## Phase 8: User Story 6 — 字典管理 (Priority: P3)

**Goal**: 两级字典维护，枚举数据免发版可配置

**Independent Test**: 新建字典项 → 表单下拉出现；停用后新建不可选、历史正常显示（quickstart.md 场景 6）

### Tests for User Story 6

- [ ] T046 [P] [US6] 接口测试 `backend/tests/api/test_dicts.py`：类型/项 CRUD、`DictItem.code` 重复 40901、删含项类型 40902、lookup 仅启用项（contracts §6）

### Implementation for User Story 6

- [ ] T047 [P] [US6] `frontend/src/api/dict.ts`
- [ ] T048 [US6] 字典服务与路由 `backend/src/services/dict_service.py` + `backend/src/api/dicts.py`：类型/项 CRUD/启停（`DictItem.code` 唯一 40901；删含项类型 → 40902）、GET /dicts/{typeCode}/items 仅返回启用项（FR-021/FR-022）
- [ ] T049 [US6] 字典管理页 `frontend/src/views/system/dict/index.vue`：类型列表 + 类型下字典项维护（排序/启停）
- [ ] T050 [US6] 通用字典下拉 `frontend/src/components/DictSelect.vue`：按类型编码拉启用项，供各表单复用
- [ ] T051 [US6] e2e：建项 → 下拉出现；停用 → 新建不可选、历史数据显示正常

---

## Phase 9: User Story 7 — 第三方登录（Google 邮箱 / 微信扫码） (Priority: P2)

**Goal**: 经 better-auth 完成 Google/微信登录并自动建号绑定

**Independent Test**: 部署配置启用平台后授权/扫码登录自动建号进入系统；未启用平台无入口且服务端拒绝（quickstart.md 场景 6）

### Tests for User Story 7

- [ ] T052 [P] [US7] 接口测试 `backend/tests/api/test_oauth.py`（Mock better-auth 端点响应）：未启用方式 42201、回调缺参/篡改 40001、标识冲突 40901、首次建号绑定

### Implementation for User Story 7

- [ ] T053 [US7] 第三方身份同步 `backend/src/services/oauth_service.py`：以 `UserOauthAccount(provider, open_id)` 复合唯一键落库——Google 取 `sub`、微信取 `unionid`（缺失回退 `openid`）；首次登录自动建号并绑定（FR-027），已绑定身份冲突 → 40901
- [ ] T054 [US7] OAuth 路由 `backend/src/api/auth.py`（扩展 T020）：GET /auth/oauth/{provider}/login（302 发起）、GET /auth/oauth/{provider}/callback（校验 state；成功发同构 JWT 后 302 回前端；FR-026/FR-028/FR-029）
- [ ] T055 [US7] 登录页第三方入口 `frontend/src/views/login/index.vue`（扩展 T022）：按 /auth/methods 渲染 Google / 微信扫码按钮（微信经 frontend/server 内 better-auth 的 qrconnect 流程，research.md D2）
- [ ] T056 [US7] e2e：Google 授权建号登录；再次登录进原账号；未启用平台无入口且直调被拒；三方式 JWT 同构（FR-030）

---

## Phase 10: Polish & Cross-Cutting

**Purpose**: 质量门禁与收尾

- [ ] T057 覆盖率门禁：`uv run pytest --cov=src --cov-report=term` 达 ≥80%（宪法 VII），不足补测
- [ ] T058 [P] 安全复查：JWT 篡改/过期/越权抽查（quickstart.md §7：改 payload 不重签 → 40101；无权限 → 40301）
- [ ] T059 [P] 文档收尾：根 `README.md` 运行说明（compose 启动、环境变量、OAuth 配置指引）
- [ ] T060 全量验证：`docker compose up -d --build` 全流程 + quickstart.md 全部场景通过 + pre-commit 钩子通过

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: 无依赖，立即开始；T001 → T002/T003/T004
- **Foundational (Phase 2)**: 依赖 Setup；T008→T012→T015；T013→T014→T016；T017/T018 可与后端并行
- **User Stories (Phase 3~9)**: 全部依赖 Foundational 完成
  - **硬依赖链**：US2 依赖 US1（用户管理需主框架与登录）；US3/US4 依赖 US1（可并行，US3 的权限绑定依赖 US4 的权限点数据）；US5 依赖 US1（菜单管理扩展 menu_service）；US6 依赖 US1；**US7 依赖 US1（认证路由扩展）**
  - 建议顺序：US1 → （US2 ∥ US4）→ US3 → （US5 ∥ US6）→ US7
- **Polish (Phase 10)**: 依赖全部故事完成

### Within Each User Story

- 测试先写且失败 → 服务 → 路由 → 前端 API → 页面 → e2e
- backend（T0xx 服务/路由）与 frontend/src/api 封装（[P] 标注）可并行

### Parallel Opportunities

- Setup：T003/T004/T005/T006/T007 全并行
- Foundational：T009/T010/T011 并行；T017/T018 与后端并行
- 故事内：各 [P] 测试与 API 封装任务；跨故事：US2∥US4、US5∥US6

---

## Parallel Example: User Story 1

```bash
# 测试先行（与实现并行启动）：
Task: "接口测试 backend/tests/api/test_auth.py"        # T019
# 实现就绪后验证：
Task: "认证路由与服务 backend/src/api/auth.py"          # T020
Task: "菜单可见性服务 backend/src/services/menu_service.py" # T021
Task: "登录页 frontend/src/views/login/index.vue"       # T022
Task: "主框架 frontend/src/layouts/MainLayout.vue"      # T023
```

---

## Implementation Strategy

### MVP First（仅 US1）

1. Phase 1 Setup → 2. Phase 2 Foundational（阻塞门）→ 3. Phase 3 US1 → **STOP：独立验证场景 1 → 可演示**

### Incremental Delivery

Setup + Foundational → US1（MVP）→ US2/US4 → US3 → US5/US6 → US7 → Polish；每故事独立可测、可交付。

### Parallel Team Strategy

Foundational 完成后：A 负责 US1→US7（认证线）；B 负责 US2→US3（用户/角色线）；C 负责 US4→US5→US6（配置线）；Polish 共同收尾。

---

## Notes

- [P] = 不同文件、无未完成依赖
- 每个 Story 结束在 Checkpoint 处独立验证后再继续
- 每任务或逻辑组完成后提交；pre-commit 门禁生效（宪法工作流）
- 避免模糊任务、同文件冲突与破坏故事独立性的跨故事依赖
