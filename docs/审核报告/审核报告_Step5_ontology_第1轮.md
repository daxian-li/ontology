# Step 5 审计报告：编码实现层（标准审查·第1轮）

> **审查对象**：`/Users/huage/WorkBuddy/ontology/app/` 后端代码、`/Users/huage/WorkBuddy/ontology/frontend/` 前端代码、`/Users/huage/WorkBuddy/ontology/任务看板.md` Step 5 任务清单、`/Users/huage/WorkBuddy/ontology/requirements.txt`、`/Users/huage/WorkBuddy/ontology/deploy/`
> **上游基准**：
> - 整体方案 `docs/整体方案_ontology_V3.0.md` §3 能力体系、§4 本体设计（10 种实体类型、8 核心边、四行三列铁律、知识治理五原则）
> - 需求文档 `docs/v1_源策财税MVP/结构化需求文档_ontology_V1.0.md` 30 个 REQ
> - 架构设计 `docs/v1_源策财税MVP/技术架构设计方案_ontology_V1.0.md` §5 Service/API 清单、§6 前端设计、§7 安全
> **审查视角**：项目规划师 + 系统架构师，重点验证「整体方案是否得到充分实现」
> **审查模式**：标准审查
> **审查日期**：2026-07-16

---

## 1. 修复确认（上一轮 Step 4 P1 是否在本次 Step 5 修复）

| 编号 | 上一轮问题 | 状态 | 本轮验证结论 |
|------|-----------|:----:|-------------|
| P1-2 | 任务看板 API 路径与架构 §5.3 不一致（12 处，5 处实质性） | ❌ | 未修复，且**新增前后端不匹配**：后端实现路径改为 `/api/collect/documents/upload`、`/api/collect/documents/{id}/extract`、`/api/reasoning/*`，与架构 §5.3 仍不一致；前端 ReviewLayout 调用 `/api/build/staging/batch/{id}`、`/approve`、`/reject` 等不存在的后端端点 |
| P1-1 | Task A3 验收标准写「8 种实体类型」 vs 架构 10 种 | ❌ | 未修复。代码层面 `kg_nodes` 表 `node_type` CHECK 只支持 4 种（axiom/theorem/entity_type/regulation），整体方案定义的 10 种实体类型中 TaxType/Scenario/Risk 未实现，Rule/Parameter/Action 被拆为独立表而非 KG 实体节点 |
| P1-3 | Token 存 localStorage 违反安全红线 | ❌ | 未修复。`frontend/src/lib/api.ts` 仍使用 `localStorage`；且后端**完全没有 JWT 认证保护**，所有 API 均公开可访问 |

**结论**：Step 4 提出的 3 个 P1 在 Step 5 编码实现中均未修复，且部分问题（API 路径、前后端契约）进一步恶化。

---

## 2. 验证详情：整体方案充分实现性逐项核对

### 2.1 实体类型体系：10 种定义 vs 代码实现

**整体方案 §4.2 要求**：MVP 核心实体类型 10 种：Regulation、TaxType、Enterprise、Tenant、User、Scenario、Rule、Parameter、Action、Risk。

**代码实际**：

| 实体类型 | 方案要求 | 代码实现 | 状态 |
|---------|---------|---------|:----:|
| Regulation | 入 KG 节点 | `kg_nodes` 支持 `node_type='regulation'` | ✅ |
| Enterprise | 入 KG 节点或独立表 | 独立表 `enterprises` | ⚠️ 有表但非 KG 节点 |
| Tenant | 入 KG 节点或独立表 | 独立表 `tenants` | ⚠️ 有表但非 KG 节点 |
| User | 入 KG 节点或独立表 | 独立表 `users` | ⚠️ 有表但非 KG 节点 |
| TaxType | 入 KG 节点 | **无独立表，未入 `kg_nodes`** | ❌ |
| Scenario | 入 KG 节点 | **无独立表，未入 `kg_nodes`** | ❌ |
| Rule | 入 KG 节点 | 独立表 `kg_rules` | ⚠️ 有表但非 KG 节点 |
| Parameter | 入 KG 节点 | 独立表 `derived_params` | ⚠️ 有表但非 KG 节点 |
| Action | 入 KG 节点 | 独立表 `actions` | ⚠️ 有表但非 KG 节点 |
| Risk | 入 KG 节点 | **无独立表，未入 `kg_nodes`** | ❌ |

`kg_nodes` 表注释（第 3-8 行）自相矛盾：注释说「TBox 定义 10 种实体类型」，但 CHECK 约束只接受 4 种。`DualModelExtractor.EXTRACTION_SCHEMA` 枚举也只包含 8 种（缺 Tenant/User）。

**判定**：整体方案 §4.2 的 10 种实体类型**未充分实现**，3 种完全缺失（TaxType/Scenario/Risk），5 种以独立表形式存在但脱离了 KG 图谱体系。这将导致后续图遍历、推理链无法覆盖这些核心概念。

### 2.2 四行三列铁律

**整体方案 §4.4 要求**：

```
                   axiom     theorem    corollary
kg_nodes           ✅          ✅          ❌
knowledge_blocks   ❌          ✅          ✅
derived_params     ❌          ✅          ✅
kg_rules           ❌          ✅          ✅
```

**代码实际**：

- `kg_nodes` 存储 axiom/theorem（✅）
- `knowledge_blocks` 存储 corollary/risk/case/action_step，但 block_type 也允许 `theorem`（⚠️ 与铁律不完全一致，虽然架构允许 theorem SSOT 入 blocks）
- `derived_params` 存储参数（✅）
- `kg_rules` 存储 IF-THEN 规则（✅）
- `evidence_id` 字段在 `kg_nodes`/`kg_edges` 上存在，但非 NOT NULL（⚠️ 整体方案要求「四行三列铁律」强制 evidence_id NOT NULL，代码未加此约束）
- `node_type` CHECK 缺少 corollary（✅ 符合铁律，corollary 不入 kg_nodes）

**判定**：四行三列铁律**基本落地**，但 `evidence_id` 未强制 NOT NULL 是重要缺口，会影响证据链可追溯性。

### 2.3 8 种核心边 + 4 应用层边

**整体方案 §4.3 要求**：8 核心边（derives_from/sourced_from/constrains/depends_on/applies_to/relates_to/contradicts/supersedes）+ 4 应用层边（triggers/affects/requires/has_evidence）。

**代码实际**：`kg_edges` 的 CHECK 约束正确包含 12 种边类型（✅）。`seed_data.py` 插入了 47 条边，覆盖 8 核心边 + 4 应用层边示例（✅）。`BFS_EDGE_TYPES` 正确定义了核心边（✅）。

**判定**：边类型体系**充分实现**。

### 2.4 知识治理五原则（§11 决策 14-18）

| 原则 | 方案要求 | 代码实现 | 状态 |
|------|---------|---------|:----:|
| 14 暂存门禁 V1-V4 | 四道校验：引用完整性、废止一致性、类型相容性、域一致性 | `staging.py` 有 `StagingGate.create_batch`，但 V3 使用「Action 缺少 source_span」替代了类型相容矩阵；V4 阈值「5 个域」方案未明确；`TYPE_COMPATIBILITY` 矩阵定义但未使用 | ⚠️ 部分实现 |
| 15 证据链 | 每 fact 必须 evidence_id | `kg_nodes`/`kg_edges` 有 `evidence_id` 但 nullable | ⚠️ 未强制 |
| 16 分层发布 | V1-V4 通过才可发布 | 已实现 `status="passed"` 才允许 `publish` | ✅ |
| 17 实体消歧加权评分 | 0.45×name + 0.2×type + 0.2×domain + 0.15×neighbor，阈值 0.85/0.60 | `Disambiguator.score()` 公式正确，但 neighbor_similarity 硬编码 0.0，财税增强因子（law_level/extraction_quality/recency）未实现 | ⚠️ 公式骨架对，增强因子缺失 |
| 18 消歧与回滚 | 人工判定 + rollback_group | `rollback_group` 字段存在，但 rollback 仅改状态未真正删除已发布节点 | ⚠️ 软回滚 |

**判定**：知识治理原则**骨架落地，细节不足**。

### 2.5 决策卡结构（REQ-D2 / Task C2）

**整体方案要求**：决策卡必须包含：结论前置（红/黄/绿徽章）、依据链（结论→规则→定理→公理→法规原文，可展开）、计算过程表格、风险标签、不确定项、Action 建议操作、置信度 0-100%、反馈按钮（👍/👎）。

**前端实际**（`frontend/src/components/chat/DecisionCard.tsx`）：

- ✅ 结论徽章（红/黄/绿）
- ✅ 置信度/覆盖度进度条
- ⚠️ 依据链：只有 `label/type/snippet` 三级，没有 `answer → rule → theorem → axiom → regulation` 五级展开
- ❌ 计算过程表格（无 `CalculationTable`）
- ✅ 风险提示
- ⚠️ Action：只有 `steps` 字符串数组，没有结构化 `actions`（含类型/时限/权限）
- ❌ 反馈按钮 👍/👎（DecisionCard 组件未包含）
- ❌ 操作栏（复制/导出 PDF/分享链接）
- ❌ `/report/[thread_id]` 页面不存在

**判定**：决策卡**结构不完整**，前端未实现完整 DecisionCard 规范。

### 2.6 多租户隔离（S2 / Task D1）

**整体方案要求**：双层隔离——行业参考本体（TBox）只读，企业本体（ABox）物理隔离，租户间数据不泄露。

**代码实际**：

- `tenants`、`users`、`enterprises` 表存在（✅）
- `tenant_id` 默认写死为 1，无 JWT 解析（❌）
- 所有 API 无认证依赖，任何请求都可访问（❌）
- 没有行级隔离（data_isolation_key 未启用）

**判定**：多租户隔离**未实现**。

### 2.7 API 端点与架构 §5.3 一致性

| 架构要求 | 后端实际 | 状态 |
|---------|---------|:----:|
| `/api/collect/documents` | `/api/collect/documents/upload` | ❌ |
| `/api/collect/extract/{chunk_id}` | `/api/collect/documents/{chunk_id}/extract` | ❌ |
| `/api/collect/import/structured` | `/api/collect/documents/import` | ❌ |
| `/api/collect/few-shots/*` | **缺失** | ❌ |
| `/api/organize/candidates`, `/candidates/{id}/review` 等 | **缺失** | ❌ |
| `/api/reason/*` | `/api/reasoning/*`（前缀错误） | ❌ |
| `/api/reason/detect-conflicts`, `/conflicts`, `/golden-set/*` | **缺失** | ❌ |
| `/api/ask/calculate`, `/threads`, `/coverage/{thread_id}` | **缺失** | ❌ |
| `/api/knowledge/graph`, `/blocks/{id}`, `/lineage/{node_id}` | **缺失** | ❌ |
| `/api/status`, `/api/config` | **缺失** | ❌ |

**判定**：API 端点与架构契约**严重不一致**，前端无法按架构文档调用后端。

### 2.8 前端路由与架构 §6.1 一致性

| 架构要求 | 前端实际 | 状态 |
|---------|---------|:----:|
| `/` → LoginPage | `/` 重定向到 `/login` 或 `/dashboard` | ⚠️ 功能等价 |
| `/dashboard` | ✅ | ✅ |
| `/report/[thread_id]` | **缺失** | ❌ |
| `/knowledge` | ✅ | ✅ |
| `/review` | ✅ | ✅ |
| `/settings` | ✅ | ✅ |
| `/contract`, `/policy` | 架构标 V0.2，当前未实现 | ✅（符合 V0.1 范围） |

**判定**：前端路由缺少 `/report/[thread_id]`，影响决策报告详情功能。

### 2.9 测试质量

`app/tests/test_api.py` 声称覆盖 31 个端点，但：

- 断言大量是 `status_code in (200, 400, 500)` 的宽泛范围，无法判定功能正确性
- 无数据正确性验证（如创建 axiom → theorem → 边后能否 BFS 遍历）
- 无决策卡结构验证
- 无 JWT/权限验证
- 没有 `test_reasoning.py`、`test_deciding.py`、`test_e2e.py`（Task C1/C2/D5 要求）

**判定**：测试是 **smoke test，不是功能验收测试**，不能证明 Step 5 完成。

### 2.10 依赖与部署

- `requirements.txt` 第 11 行 `pysqlite3-binary>=0.5.*` 语法错误，**pip 安装直接失败**
- `Dockerfile.backend` 会基于 `requirements.txt` 安装，**Docker 构建必然失败**
- `docker-compose.yml` 数据卷未挂载 `./data/enterprises/`（Task D4 验收标准要求）

**判定**：项目**无法通过标准依赖安装和 Docker 构建**。

---

## 3. 新增问题清单

### P0（阻塞）

| 编号 | 问题 | 影响 | 修复建议 |
|------|------|------|---------|
| P0-1 | `requirements.txt` 第 11 行 `pysqlite3-binary>=0.5.*` 语法非法，pip 安装失败 | 项目无法部署，Docker 构建失败，CI 无法运行 | 改为 `pysqlite3-binary>=0.5.0` 或根据 SQLite 版本移除 |

### P1（严重）

| 编号 | 问题 | 影响 | 修复建议 |
|------|------|------|---------|
| P1-1 | `kg_nodes` 只支持 4 种 `node_type`，TaxType/Scenario/Risk 完全缺失，Rule/Parameter/Action 有独立表但非 KG 实体 | 整体方案 §4.2 的 10 实体类型未实现，图推理无法覆盖核心概念 | 扩展 `kg_nodes.node_type` CHECK 或建立 TaxType/Scenario/Risk 表，并将 Rule/Parameter/Action 与 KG 关联 |
| P1-2 | 后端 API 路径与架构 §5.3 多处不一致，且缺失大量端点（few-shots、conflicts、golden-set、threads、calculate、lineage、graph 等） | 前端和第三方无法按架构文档集成，架构契约失效 | 以架构 §5.3 为权威源，统一 API 路径并补齐缺失端点 |
| P1-3 | 前端 ReviewLayout 调用不存在的后端 API（`/api/build/staging/batch/{id}`、`/approve`、`/reject`） | 审核工作台无法工作 | 前后端对齐：要么后端补接口，要么前端改调用 |
| P1-4 | 后端完全无 JWT 认证依赖，所有 API 公开；前端 token 存 localStorage | 安全红线 violated，多租户隔离形同虚设 | 实现 `get_current_user` 依赖，token 改 httpOnly Cookie 或至少说明 MVP 临时 |
| P1-5 | `evidence_id` 未强制 NOT NULL，影响证据链可追溯性 | 四行三列铁律执行不严格 | 加约束或按架构要求确保必填 |
| P1-6 | 测试是 smoke test，无功能断言；缺少 `test_reasoning.py`、`test_deciding.py`、`test_e2e.py` | 无法验证 Step 5 真实完成 | 重写测试为功能验收测试，覆盖决策卡结构、BFS 推理、端到端管线 |
| P1-7 | 前端 DecisionCard 缺少完整五级依据链、计算表、结构化 actions、反馈按钮、操作栏 | REQ-D2 未充分实现 | 补全组件结构，与 `/api/ask` 返回字段对齐 |
| P1-8 | 缺少 `/report/[thread_id]` 页面 | 架构 §6.1 要求的功能缺失 | 实现报告详情页 |
| P1-9 | `StagingGate` V3 类型相容矩阵 `TYPE_COMPATIBILITY` 定义但未使用；V4 阈值「5 个域」无文档依据 | 暂存门禁校验逻辑不完整 | 实现类型相容矩阵校验，或明确 V4 规则 |
| P1-10 | `SchemaLoader._validate()` 只校验 name/label/definition，未实现 §4.2.4 的 5 条扩展治理规则 | 本体扩展时无约束，易膨胀失控 | 补命名空间/词汇冲突/继承约束/元数据/先对齐校验 |

### P2（建议）

| 编号 | 问题 | 修复建议 |
|------|------|---------|
| P2-1 | `frontend/src/lib/api.ts` 中 `BASE_URL='/api'` 与 `settings` 页面本地存储的 `yca_api_url` 不一致 | 统一 API base URL 配置 |
| P2-2 | `llm_client.py` fallback 第二次调用未传 `response_format` | 修复 fallback 逻辑，确保 JSON Schema 输出 |
| P2-3 | `ClassReasoner.infer_transitive_is_a` 使用 `applies_to` 边而非 `is_a` 关系，概念混淆 | 新增 `is_a` 边类型或修正实现 |
| P2-4 | `docker-compose.yml` 未挂载 `./data/enterprises/` | 按 Task D4 要求补齐数据卷 |
| P2-5 | `frontend/src/app/page.tsx` 重定向逻辑与架构 `/` → LoginPage 路径不同但功能等价 | 可接受，建议文档说明 |

---

## 4. 质量评估

### 整体方案充分实现性评分

| 维度 | 权重 | 得分 | 说明 |
|------|:----:|:----:|------|
| 实体类型体系 | 20% | 5/10 | 10 种中 3 种缺失，5 种游离于 KG 外 |
| 四行三列铁律 | 15% | 7/10 | 框架对，evidence_id 未强制 |
| 8 核心边 | 10% | 9/10 | 基本完整 |
| 知识治理五原则 | 15% | 5/10 | 骨架有，细节缺 |
| 决策卡/运行时 | 20% | 4/10 | 后端骨架有，前端结构缺 |
| 多租户/安全 | 10% | 2/10 | 几乎未实现 |
| API/前端与架构一致性 | 10% | 3/10 | 多处不一致 |
| **加权总分** | 100% | **5.1/10** | 不及格 |

### 任务看板 Step 5 声称 vs 实际

| 声称 | 实际 | 偏差 |
|------|------|------|
| 31 端点 | 后端约 32 个端点，但大量缺失且路径不一致 | 数量接近，质量不对 |
| 8 service | 实际 8 个 service（collection/organization/building/staging/reasoning/deciding/enterprise/search） | ✅ 数量对 |
| 12 前端组件 | 基本达到 | ✅ 数量对 |
| Docker + 31 测试全通过 | requirements.txt 语法错误 → 无法安装 → Docker 构建失败；测试是 smoke test | ❌ 严重夸大 |
| Step 5 全部 17 任务完成 | 多个核心功能（认证、Golden Set、冲突检测、Report 页、端到端测试）未实现 | ❌ 未完成 |

**结论**：Step 5 在「代码量」上看似完成，但在**功能正确性、架构一致性、安全性和可部署性**上远未达到整体方案要求。

---

## 5. 收敛判定

| 判定项 | 结果 |
|--------|------|
| P0 数量 | 1 |
| P1 数量 | 10 |
| P2 数量 | 5 |
| 是否可进入 Step 6 | **否** |
| 是否建议关闭 Step 5 闸门 | **否** |

**判定理由**：
1. P0-1 导致项目无法安装部署，直接阻塞。
2. 整体方案核心设计（10 实体类型、多租户隔离、安全认证、决策卡完整结构）未实现或实现不完整。
3. 前后端 API 契约不一致，实际无法联调。
4. 测试不足以证明功能正确性。

---

## 6. 下一步建议

### 必做（关闭 Step 5 闸门前）

1. **修复 P0-1**：`requirements.txt` 第 11 行改为 `pysqlite3-binary>=0.5.0`（或移除）。验证 `pip install -r requirements.txt` 通过。
2. **统一实体类型实现**：
   - 扩展 `kg_nodes.node_type` 以支持 `tax_type`、`scenario`、`risk`
   - 或创建 `tax_types`、`scenarios`、`risks` 独立表，并在 KG 图中建立映射
   - 明确 Rule/Parameter/Action 与 KG 节点的关系（可用 `node_id` 外键或 `applies_to` 边）
3. **以架构 §5.3 为权威源统一 API**：
   - 修正 `/api/collect/*` 路径前缀
   - 将 `/api/reasoning` 改回 `/api/reason`
   - 补齐缺失端点：few-shots、conflicts、golden-set、threads、calculate、lineage、graph
4. **实现 JWT 认证依赖**：所有非公开端点使用 `get_current_user`，前端改 httpOnly Cookie 或加明确注释。
5. **修复前后端不匹配**：
   - 后端补 `GET /api/build/staging/batch/{batch_id}`、`POST /api/build/staging/batch/{batch_id}/approve|reject`
   - 或前端改为调用现有 `/api/organize/candidates/*` + `/api/build/staging/publish`
6. **补全 DecisionCard 组件**：五级依据链、计算表、结构化 actions、反馈按钮、操作栏。
7. **实现 `/report/[thread_id]` 页面**。
8. **重写测试**：
   - `test_reasoning.py`：BFS 2 跳、矛盾检测、is_a 传递
   - `test_deciding.py`：决策卡结构完整、覆盖度逻辑、计算器沙箱
   - `test_e2e.py`：完整管线从文档上传到 DecisionCard

### 建议做（不影响闸门但提升质量）

- 实现 `SchemaLoader` 扩展治理规则校验。
- 实现 `StagingGate` V3 类型相容矩阵。
- 补 `Disambiguator` 财税增强因子。
- 修复 `llm_client.py` fallback 丢失 `response_format` 的问题。
- 补齐 `docker-compose.yml` 的 `enterprises` 数据卷。

---

## 附录：核心参数交叉校验表

| 来源 | 项目 | 方案值 | 代码值 | 状态 |
|------|------|--------|--------|:----:|
| 整体方案 §4.2 | MVP 实体类型数 | 10 | 实际可存储 4 种 node_type + 5 独立表，3 缺失 | ❌ |
| 整体方案 §4.3 | 核心边类型 | 8 | `kg_edges` CHECK 8+4=12 | ✅ |
| 整体方案 §4.4 | evidence_id NOT NULL | 是 | `kg_nodes` nullable | ❌ |
| 架构 §5.3 | API 端点数量 | 31 | 约 32，但路径不一致且大量缺失 | ⚠️ |
| 架构 §6.1 | 前端路由 | 8 条 | 6 条（缺 /report） | ❌ |
| 需求 REQ-S2 | 双层隔离 | 租户/企业隔离 | `tenant_id` 写死，无认证 | ❌ |
| 需求 REQ-D2 | 决策卡五要素 | 结论/依据/风险/不确定/Action | 前端缺计算表/结构化 Action/反馈 | ❌ |
| 任务看板 D4 | Docker 一键启动 | 要求 | requirements.txt 语法错误 | ❌ |
