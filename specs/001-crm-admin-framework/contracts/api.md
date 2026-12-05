# API 契约: 企业级 CRM 后台管理框架（登录 + 系统管理）

**Feature**: [spec.md](./spec.md) | **Base URL**: `/api/v1`

> REST/JSON；字段 camelCase（宪法 V）；所有响应使用统一信封；错误 MUST 结构统一（宪法 VI）。

## 统一响应信封

```json
// 成功
{ "code": 0, "message": "ok", "data": { } }
// 失败（HTTP 状态码与语义对应）
{ "code": 40901, "message": "账号已存在", "data": null }
```

| code | HTTP | 含义 |
|------|------|------|
| 0 | 200/201 | 成功 |
| 40001 | 400 | 参数格式错误 |
| 40101 | 401 | 未登录 / 凭证无效 |
| 40102 | 401 | 会话已过期 |
| 40301 | 403 | 已登录但无此操作权限 |
| 40401 | 404 | 资源不存在 |
| 40901 | 409 | 唯一性冲突（账号/编码重复） |
| 40902 | 409 | 删除被引用阻止（角色被占用、父菜单有子级等） |
| 42201 | 422 | 业务校验失败（停用自己、密钥格式不符等） |
| 50001 | 500 | 服务器内部错误（不暴露细节） |

## 分页约定

列表接口统一：`?page=1&pageSize=20&keyword=xxx`（pageSize 上限 100）；
响应 `data = { "items": [...], "total": 123, "page": 1, "pageSize": 20 }`。

## 鉴权约定

- 除「登录相关接口」外全部要求会话凭证：`Authorization: Bearer <jwt>`
- 凭证过期 → 40102；权限不足 → 40301（权限点校验，FR-030 同构凭证）

## 1. 认证 Auth

| 方法 | 路径 | 说明 | 权限 |
|------|------|------|------|
| GET | /auth/methods | 登录页可用方式：`{ "password": true, "google": true, "wechat": false }`（由认证服务部署配置决定） | 公开 |
| POST | /auth/login/password | 邮箱+密码登录：`{ "email", "password" }` → `{ "accessToken", "user" }`；凭证错误返回 40001 且不区分账号/密码错误（FR-001） | 公开 |
| GET | /auth/oauth/{provider}/login | 发起 Google / WeChat 授权（302 → 平台授权页）；provider 未启用 → 42201（FR-029） | 公开 |
| GET | /auth/oauth/{provider}/callback | 平台回调；成功 → 建号/绑定并发凭证后 302 回前端；标识冲突 → 40901 | 公开 |
| POST | /auth/logout | 注销当前会话 | 登录 |
| GET | /auth/me | 当前用户信息 + 权限点编码集合 + 可见菜单树（FR-004/FR-019） | 登录 |

## 2. 用户管理 Users

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /users | 分页列表，过滤：keyword（账号/姓名）、status |
| POST | /users | 创建：`{ "username", "name", "password", "status" }`；重复账号 → 40901 |
| PATCH | /users/{id} | 编辑资料/状态：`{ "name", "status" }`；停用自己或超管 → 42201 |
| DELETE | /users/{id} | 删除（二次确认由前端承担）；删自己/超管 → 42201 |
| POST | /users/{id}/reset-password | `{ "newPassword" }` |
| PUT | /users/{id}/roles | 全量设置角色：`{ "roleIds": [] }` |

## 3. 角色管理 Roles

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /roles | 分页列表（keyword、status） |
| POST | /roles | `{ "name", "code", "status" }`；名称或编码重复 → 40901 |
| PATCH | /roles/{id} | 编辑/启停 |
| DELETE | /roles/{id} | 被用户占用 → 40902 |
| GET | /roles/{id}/permissions | 已绑定权限点 id 列表 |
| PUT | /roles/{id}/permissions | 全量绑定：`{ "permissionIds": [] }` |

## 4. 权限管理 Permissions

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /permissions | 分页列表（keyword、type、status） |
| POST | /permissions | `{ "name", "code", "type", "status" }`；编码重复 → 40901 |
| PATCH | /permissions/{id} | 编辑/启停（停用即时影响相关用户界面，FR-017） |
| DELETE | /permissions/{id} | 被角色绑定 → 40902 |

## 5. 菜单管理 Menus

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /menus/tree | 全量菜单树（管理用） |
| GET | /menus/my | 当前用户可见菜单树（侧边栏数据源，FR-004/FR-019） |
| POST | /menus | `{ "parentId", "name", "sort", "status", "permissionId" }`；层级超两级 → 42201 |
| PATCH | /menus/{id} | 编辑/排序/启停 |
| DELETE | /menus/{id} | 有子菜单 → 40902 |

## 6. 字典管理 Dictionaries

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /dict-types | 分页列表（keyword、status） |
| POST | /dict-types | `{ "name", "code", "status" }` |
| PATCH | /dict-types/{id} | 编辑/启停 |
| DELETE | /dict-types/{id} | 含字典项 → 40902 |
| GET | /dict-types/{id}/items | 项列表（含停用项，管理用） |
| POST | /dict-items | `{ "typeId", "name", "code", "sort", "status" }` |
| PATCH | /dict-items/{id} | 编辑/启停 |
| DELETE | /dict-items/{id} | |
| GET | /dicts/{typeCode}/items | 业务表单下拉数据源：仅返回启用项（FR-022） |

## 7. 登录管理

**已删除**（2026-12-05 用户裁决）：better-auth 平台参数为静态部署配置（环境变量），不提供后台动态配置；第三方登录方式启停由认证服务配置决定，登录页经 `GET /auth/methods` 感知。

## 一致性要求（供实现与测试核对）

- 所有写操作返回明确结果，禁止静默失败（FR-023）
- camelCase 字段、snake_case 存储（宪法 V）
- 内置超级管理员相关操作按 FR-011 校验
