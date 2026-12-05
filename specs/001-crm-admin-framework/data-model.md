# Data Model: 企业级 CRM 后台管理框架（登录 + 系统管理）

**Feature**: [spec.md](./spec.md) | **Branch**: `001-crm-admin-framework`

> 命名约定（宪法 V）：数据库字段/表名一律 snake_case；API JSON 字段一律 camelCase。
> 未标注 NOT NULL 的字段由实现阶段按需要细化；本文件描述结构、关系与校验规则，不含实现代码。

## 实体关系总览

```text
User ──(M2M)── Role ──(M2M)── Permission
 │                               ▲
 │(1:N 绑定)                      │(1:1 关联)
 UserOauthAccount                 Menu（树形，最多两级）
DictType ──(1:N)── DictItem

（OAuth 平台参数不在库中：由认证服务部署环境变量静态配置）
```

## 实体定义

### User（用户）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | 主键 | | |
| username | 字符串 | 全局唯一，非空 | 登录账号（邮箱或自定账号） |
| name | 字符串 | 非空 | 姓名 |
| password_hash | 字符串 | 可空 | 邮箱密码登录的凭证哈希；纯第三方登录用户可为空 |
| status | 枚举 | 非空 | enabled / disabled；disabled 立即无法登录（FR-008） |
| created_at / updated_at | 时间戳 | 非空 | |

校验规则：username 唯一冲突拒绝（FR-007）；不允许停用/删除自己与内置超级管理员（FR-011）；删除需二次确认（FR-024）。
状态转换：enabled ⇄ disabled；删除仅在无敏感依赖时允许。

### Role（角色）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | 主键 | | |
| name | 字符串 | 全局唯一，非空 | |
| code | 字符串 | 全局唯一，非空 | |
| status | 枚举 | 非空 | enabled / disabled |

校验规则：删除仍被用户占用的角色被阻止（FR-015）。

### Permission（权限点）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | 主键 | | |
| name | 字符串 | 非空 | |
| code | 字符串 | 全局唯一，非空 | |
| type | 枚举 | 非空 | menu / button / api（FR-016） |
| status | 枚举 | 非空 | enabled / disabled；停用后相关用户界面随之隐藏（FR-017） |

### Menu（菜单，树形最多两级）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | 主键 | | |
| parent_id | 外键→Menu.id | 可空 | 空 = 一级菜单；非空 = 二级菜单（FR-018） |
| name | 字符串 | 非空 | |
| sort | 整数 | 非空 | 显示顺序 |
| status | 枚举 | 非空 | enabled / disabled |
| permission_id | 外键→Permission.id | 可空 | 菜单可见性由对应权限点控制（FR-019） |

校验规则：仅允许两级，禁止更深层级；删除含子菜单的父菜单被阻止（FR-020）。
侧边栏展示 = status=enabled AND（无权限点 OR 用户拥有对应权限点）。

### UserRole（用户-角色关联）

| 字段 | 说明 |
|------|------|
| user_id + role_id | 复合唯一 |
| | 用户实际权限 = 全部角色权限点并集（FR-014）；全部角色被回收后仅保留基础访问 |

### RolePermission（角色-权限点关联）

| 字段 | 说明 |
|------|------|
| role_id + permission_id | 复合唯一 |

### DictType（字典类型）/ DictItem（字典项）

| DictType | 约束 |
|----------|------|
| id, name, code | code 全局唯一 |
| status | enabled / disabled |

| DictItem | 约束 |
|----------|------|
| id, dict_type_id | 外键→DictType.id |
| name, code | code 全局唯一（FR-021） |
| sort | 非空 |
| status | enabled / disabled；停用项不再出现在新建/编辑可选项，历史数据正常显示（FR-022） |

### UserOauthAccount（用户第三方绑定）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | 主键 | | |
| user_id | 外键→User.id | 非空 | |
| provider | 枚举 | 非空 | google / wechat |
| open_id | 字符串 | provider + open_id 复合唯一，非空 | 第三方唯一标识（微信优先 union_id，缺失时用 openid） |
| bound_at | 时间戳 | 非空 | |

规则：首次第三方登录自动建号并写入绑定（FR-027）；同一第三方身份仅对应一个账号，冲突登录被拒绝；Google 以 `sub` 为唯一标识、微信以 `unionid`（缺失时 `openid`）为唯一标识。第三方平台接入参数（clientId/secret）不在库中维护，由认证服务部署环境变量静态配置。

## 删除受限关系（引用检查清单）

| 被删对象 | 阻止条件 |
|----------|----------|
| User | 是内置超级管理员；是当前登录管理员（FR-011） |
| Role | 仍被 UserRole 引用（FR-015） |
| Permission | 仍被 RolePermission 引用（需求 FR-017 引申） |
| Menu（一级） | 存在子菜单（FR-020） |
| DictType | 存在字典项 |

## 初始化数据（内置）

- 超级管理员账号（不可删除，FR-025）+ 完整权限角色
- 「系统管理」一级菜单 + 五个二级菜单（用户/菜单/权限/角色/字典）
- 第三方登录平台参数：环境变量静态配置，未配置的平台即不可用（登录页不展示）
