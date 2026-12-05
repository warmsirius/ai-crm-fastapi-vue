<!--
SYNC IMPACT REPORT
- Version change: 1.0.0 → 1.1.0（MINOR：新增原则与实质扩展，无原则删除）
- Modified principles:
  - V. 简单性（YAGNI） → I. MVP 精神与拒绝过度设计（扩展：并入 MVP 与 KISS）
  - III. 测试优先 → VII. 可测试性设计（扩展：覆盖率 ≥80%、接口全覆盖、e2e、可 Mock 依赖）
- Added principles:
  - II. 可维护性与开闭原则（OCP）
  - III. DRY 与细粒度拆分（SRP，禁 God Object/Function）
  - IV. 职责分离（SoC）
  - V. 官方命名规范（JSON camelCase / DB snake_case）
  - VI. 防御性错误处理（禁静默失败）
  - IX. AI 协作准则（禁脑补需求、严守技术栈）
- Added sections: 技术栈与约束（落地具体选型）、开发工作流（pre-commit 质量门）
- Removed sections: 无
- Resolved TODOs:
  - TODO(DATABASE) → PostgreSQL（已确定）
- Remaining TODOs:
  - TODO(AUTH): 认证/权限方案（JWT/Session、RBAC 模型）待首个特性规格确定
-->
# ai-crm-fastapi-vue3 Constitution

## Core Principles

### I. MVP 精神与拒绝过度设计（NON-NEGOTIABLE）
严格专注于 `/speckit.specify` 定义的当下需求，只实现满足该业务逻辑的最少代码，优先交付具备核心价值的可运行版本。
坚守 YAGNI 与 KISS：严禁为「未来可能会用到」的假想情境预先建立复杂接口或过深抽象层。
理由：空转的预设计是最大的浪费，可运行的最小版本才是价值的载体。

### II. 可维护性与开闭原则
系统设计 MUST 符合开闭原则（OCP）：新增功能只需扩充新模块，MUST NOT 大幅修改或破坏既有代码。
理由：保证项目长期健康迭代，降低每次变更的波及面。

### III. DRY 与细粒度拆分（NON-NEGOTIABLE）
严格遵守 DRY，杜绝 WET：共享逻辑 MUST 抽取为独立模块、共享函数或常量。
坚守单一职责原则（SRP）：文件、类与函数 MUST 细粒度拆分；严禁产生包山包海的 God Class
或动辄数百行的 God Function。
理由：重复与巨型单元是缺陷滋生与维护成本的两大来源。

### IV. 职责分离
维持高内聚、低耦合：商业逻辑 MUST 与框架细节（HTTP 请求处理、数据库连接）完全隔离。
理由：业务核心不绑死框架，才能独立测试与替换技术实现。

### V. 官方命名规范
严格遵守语言与框架的官方命名惯例。跨系统数据边界 MUST 统一：
REST API 的 JSON 字段一律 camelCase，数据库映射一律 snake_case。
理由：命名是最低成本的文档；边界统一避免两头映射混乱。

### VI. 防御性错误处理
禁止静默失败（Silent Failures）。系统边界（API 输入、数据库读写、外部服务调用）
MUST 实现清晰的错误捕捉，并以合适的 HTTP 状态码返回。
理由：静默失败会让数据错误在系统内扩散，CRM 数据尤其不可容忍。

### VII. 可测试性设计（NON-NEGOTIABLE）
所有核心商业逻辑 MUST 易于单元测试；依赖项（外部 API、数据库）MUST 具备可 Mock 的设计。
每个交付的功能模块 MUST 附带自动化测试（单元或集成测试），聚焦商业逻辑与边界条件；
接口 MUST 全覆盖并包含 e2e 测试，整体测试覆盖率不低于 80%。
理由：可测试是可维护的前提，覆盖率红线防止测试债务累积。

### VIII. 中文产出（NON-NEGOTIABLE）
所有规格、计划、任务、清单与报告一律使用中文书写；代码、标识符与提交信息遵循英文惯例。
理由：团队沟通语言为中文，中文文档降低评审与维护成本。

### IX. AI 协作准则（NON-NEGOTIABLE）
不擅自发明需求：若 `/speckit.specify` 的需求描述存在模糊地带，AI MUST 主动提问澄清，
严禁自行脑补并实现未经确认的商业逻辑。
严守技术栈限制：生成代码时 MUST 绝对服从 `/speckit.plan` 指定的语言、框架与套件版本，
严禁擅自引入未经授权的第三方依赖或工具。
理由：AI 的自由发挥必须被限定在已确认的需求与已批准的技术栈之内。

## 技术栈与约束

- 前端：Vue3 + TypeScript（严格模式）；组件库 TDesign Vue Next；图表库 Apache ECharts。
- 后端：FastAPI；数据库 PostgreSQL；缓存 Redis。
- 格式与检查：前端统一 ESLint + Prettier；后端 Black 自动格式化 + Ruff 检查。
- API 风格：REST/JSON，字段 camelCase；错误响应 MUST 使用统一的错误结构。
- 未列出的新技术引入 MUST 在 `/speckit.plan` 阶段记录理由并更新本节；
  依赖版本以 `/speckit.plan` 指定为准。
- TODO(AUTH): 认证/权限方案（JWT/Session、RBAC 模型）待首个特性规格确定。

## 开发工作流

- 一律走 Spec Kit 流程：`/speckit.specify` → `/speckit.plan` → `/speckit.tasks` → `/speckit.implement`；
  模糊需求在 `/speckit.plan` 前先 `/speckit.clarify`。
- 质量门：实现完成的定义 = 接口测试与 e2e 测试通过、覆盖率 ≥80%；
  所有提交 MUST 通过 pre-commit 钩子；未通过不得提交或进入下一个特性。
- 每个特性完成后 MUST 对照本宪法自检：MVP 无过度设计、无重复代码、边界错误处理齐全、中文产出。

## Governance

- 本宪法优先于其他一切开发惯例；冲突时以宪法为准。
- 修正案：通过编辑本文件提出，MUST 更新 Sync Impact Report、版本号与 Last Amended 日期，
  并在语义化版本规则下递增（MAJOR=原则删除/重定义，MINOR=新增原则或实质扩展，PATCH=措辞澄清）。
- 合规检查：`/speckit.analyze` 与每次特性自检 MUST 验证与本宪法的兼容性；
  无法满足宪法的技术决策 MUST 先修宪再实施。

**Version**: 1.1.0 | **Ratified**: 2026-12-05 | **Last Amended**: 2026-12-05
