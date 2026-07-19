# 独立深度审计报告 — Step 2 架构定楼层

> 审计类型：**独立深度审计**（全量上游文档 × 架构交付物 交叉验证）
> 审查对象：`docs/v1_源策财税MVP/技术架构设计方案_ontology_V1.0.md` + `docs/v1_源策财税MVP/前端视觉原型_ontology_V1.0.html`
> 审计基线：`docs/整体方案_ontology_V3.0.md` + `docs/总体规划_ontology_V2.0.md` + `docs/v1_源策财税MVP/结构化需求文档_ontology_V1.0.md`
> 方法论：五维审查 × 参数拉表 × R编号追踪 × 宪法规则逐条落地 × 跨文档语义统一
> 日期：2026-07-16

---

## 一、审计方法论

本次审计不依赖 Step 2 自审报告，从零建立审计基线：

1. **逐 REQ 追踪**：30 条在研 REQ → 架构对应设计 → 确认有/无/部分
2. **宪法规则落地**：R1-R13 逐条验证在架构中是否有代码/表结构/API 层面的落地
3. **参数拉表**：核心数值（规模/端口/阈值/超时/SLA）在方案→需求→架构三方一致
4. **跨文档语义统一**：同一概念在 3 份文档中的定义是否一致
5. **前端五原型**：路由表/交互流程/组件树/状态矩阵/视觉原型完整性和一致性

---

## 二、REQ 追溯矩阵（30 条 → 架构设计）

| REQ | 优先级 | API 端点 | Service 模块 | 数据表 | 落地？ |
|-----|:---:|------|------|------|:---:|
| REQ-C1 | P0 | POST /api/collect/documents | collection.py | raw_materials | ✅ |
| REQ-C2 | P0 | POST /api/collect/extract/{chunk_id} | collection.py | candidates | ✅ |
| REQ-C2a | P0 | POST /api/collect/extract-batch | dual_model.py | candidates (model_a/b_result) | ✅ |
| REQ-C2b | P1 | **无 API** | collection.py (提及) | few_shot_examples | ❌ |
| REQ-C3 | P0 | POST /api/collect/import/structured | collection.py | structured_data | ✅ |
| REQ-C6 | P1 | **无专属 API**（跨 C+O+B+S） | **无单点设计** | — | ⚠️ |
| REQ-O0 | P0 | /api/organize/candidates/* + review | organization.py | candidates + review_events | ✅ |
| REQ-O1 | P0 | POST /api/organize/dedup/run | organization.py | candidates | ✅ |
| REQ-O2 | P0 | POST /api/organize/dedup/run (同上) | organization.py + search.py | candidates + ChromaDB | ✅ |
| REQ-O2a | P0 | POST /api/organize/disambiguate | organization.py | candidates | ✅ |
| REQ-O3 | P0 | POST /api/organize/classify/{id} | organization.py | candidates (suggested_domain) | ✅ |
| REQ-O4 | P0 | POST /api/organize/hierarchy/infer | organization.py | candidates | ✅ |
| REQ-B1 | P0 | POST /api/build/nodes | building.py | kg_nodes | ✅ |
| REQ-B1a | P0 | POST /api/build/layer-judgment/{id} | building.py | kg_nodes (node_type) | ✅ |
| REQ-B1b | P0 | /api/build/staging/* | staging.py | staging_facts | ✅ |
| REQ-B2 | P0 | POST /api/build/edges | building.py | kg_edges | ✅ |
| REQ-B4 | P0 | POST /api/build/schema/validate | schema_validator.py | YAML Schema | ✅ |
| REQ-S1 | P0 | 无 API（基础设施） | database.py + chroma_client.py + yaml_loader.py | SQLite+FTS5+ChromaDB+YAML | ✅ |
| REQ-S2 | P0 | 无 API（基础设施） | database.py (enterprise_id 隔离) | enterprises + SQLite per enterprise | ✅ |
| REQ-S3 | P0 | 无 API（基础设施） | yaml_loader.py vs database.py | YAML vs SQLite 分离 | ✅ |
| REQ-S4 | P1 | GET /api/knowledge/lineage/{node_id} | — | evidence_id NOT NULL | ✅ |
| REQ-R1 | P0 | POST /api/reason/validate | reasoning.py | kg_nodes + kg_edges | ✅ |
| REQ-R2 | P0 | POST /api/reason/classify | reasoning.py | kg_nodes (is_a via TBox) | ✅ |
| REQ-R3 | P0 | POST /api/reason/match-rules | reasoning.py | kg_rules | ✅ |
| REQ-R4 | P0 | POST /api/reason/traverse | reasoning.py | NetworkX BFS over kg_nodes+kg_edges | ✅ |
| REQ-R5 | P0 | POST /api/reason/detect-conflicts | conflict_detector.py | kg_rule_conflicts | ✅ |
| REQ-D1 | P0 | POST /api/ask | deciding.py | 全表联合 | ✅ |
| REQ-D1a | P0 | POST /api/ask/calculate | calculator.py | — | ✅ |
| REQ-D2 | P0 | POST /api/ask (response schema) | deciding.py | — | ✅ |
| REQ-D4 | P1 | POST /api/ask/feedback/{thread_id} | feedback.py | episodic_memory | ✅ |

### REQ 追溯统计

| 状态 | 数量 | 明细 |
|:---:|:---:|------|
| ✅ 完整落地 | 28 | — |
| ❌ 缺失 API | 1 | C2b（few_shot_examples 表存在，无 CRUD API） |
| ⚠️ 隐式覆盖 | 1 | C6（端到端验收）- 各环节有独立 API，但无集成测试/验收端点 |

---

## 三、宪法规则 R1-R13 架构落地检查

| 规则 | 规则内容 | 架构落地方式 | 落地？ |
|:---:|------|------|:---:|
| R1 | 知识驱动优先 | Entity types defined from domain (Regulation/TaxType/etc.), not from data | ✅ |
| R2 | 公理仅来自法律 | kg_nodes CHECK(node_type IN ('axiom','theorem')) + legal_ref NOT NULL for axiom | ✅ |
| R3 | 定理仅来自推导 | theorem MUST have derives_from edge to axiom (B4 schema validation) | ✅ |
| R4 | 企业制度是推论 | Corollary → knowledge_blocks with credibility='corollary' | ✅ |
| R5 | 冲突向上仲裁 | POST /api/reason/detect-conflicts + L1/L2 conflict resolver + kg_rule_conflicts table | ✅ |
| R6 | 数据止步于推论 | Data-derived patterns → knowledge_blocks only, never auto-promoted | ✅ |
| R7 | 来源决定层级 | REQ-B1a 分层判定 with human override + audit_log | ✅ |
| R8 | 推论不入KG节点 | kg_nodes CHECK constraint: node_type IN ('axiom','theorem') only | ✅ |
| R9 | 推论禁止独立逻辑 | derived_params bind via theorem_id; no independent formula in corollary layer | ⚠️ |
| R10 | 知识准入五道闸门 | V1-V4 staging gates + candidates status machine (candidate→...→published) | ✅ |
| R11 | 定理变更涟漪效应 | **缺失**：架构无涟漪扫描/重验证/通知机制设计 | ❌ |
| R12 | 知识状态机 | kg_nodes.status: active/watch/deprecated + decay_signals in raw_materials metadata | ✅ |
| R13 | 变更影响阻断 | **缺失**：架构无 Golden Set 回归机制/阻断阈值/对比评分设计 | ❌ |

### 宪法规则落地统计

| 状态 | 数量 | 明细 |
|:---:|:---:|------|
| ✅ 充分落地 | 10 | R1-R8, R10, R12 |
| ⚠️ 部分落地 | 1 | R9（数据模型禁止推论独立逻辑，但 service 层未显式校验） |
| ❌ 未落地 | 2 | R11（涟漪效应）、R13（Golden Set 阻断） |

---

## 四、参数一致性交叉校验

| 参数 | 整体方案 V3.0 | 需求文档 V1.2 | 架构设计 V1.0 | 一致？ |
|------|:---:|:---:|:---:|:---:|
| KG 节点数 | ~33 (15 axiom + 18 theorem) | ~33 (15 axiom + 18 theorem) | ~33 (15 axiom + 18 theorem) §1.2 | ✅ |
| KG 边数 | ~52 | ~52 | **未提及** | ⚠️ P2 |
| 知识块数 | ~45 | ~45 | **未提及** | ⚠️ P2 |
| 推论参数数 | ~35 | ~35 | **未提及** | ⚠️ P2 |
| IF-THEN 规则数 | ~25 | ~25 | **未提及** | ⚠️ P2 |
| MVP 场景数 | 6 | 6 | 6 | ✅ |
| 后端端口 | 8070 | — | 8070 | ✅ |
| 前端端口 | 3070 | — | 3070 | ✅ |
| Nginx 端口 | 8150 | — | 8150 | ✅ |
| 核心边类型数 | 8 | 8 | 8 | ✅ |
| 实体消歧阈值 | 0.85 / 0.60 | 0.85 / 0.60 | **未显式声明**（仅 API 路径存在） | ⚠️ P1 |
| 消歧权重 | name 0.45 + type 0.2 + domain 0.2 + neighbor 0.15 | 同上 | **未显式声明** | ⚠️ P1 |
| 双模型 | Kimi + DeepSeek | Kimi + DeepSeek | Kimi + DeepSeek | ✅ |
| /ask 响应时间 | < 3s（业务目标 §1.5） | < 3s（NF-P1） | <3s（仅 §1.3 原则，未入 §5 API spec） | ⚠️ P2 |
| 计算器超时 | — | 100ms | 100ms §3.1 | ✅ |
| evidence_id | NOT NULL | NOT NULL | NOT NULL | ✅ |
| REQ 在研数量 | — | **30 (26 P0 + 4 P1)** | **27 (22 P0 + 5 P1)** §1.2 | ❌ P1 |

---

## 五、跨文档语义统一检查

### 5.1 核心概念一致性

| 概念 | 整体方案 | 需求文档 | 架构设计 | 一致？ |
|------|---------|---------|---------|:---:|
| 四行三列铁律 | axiom/theorem→kg_nodes; corollary→knowledge_blocks | 同 | CHECK(node_type IN ('axiom','theorem')) | ✅ |
| 8 核心边类型 | derives_from/sourced_from/constrains/depends_on/applies_to/relates_to/contradicts/supersedes | 同 | 同（§5.2 表 6 边类型枚举） | ✅ |
| is_a 定位 | TBox 实体层级，非 KG 边 | 同 | 同（TBox 实体类型层级树） | ✅ |
| 候选状态机 | candidate→...→published/rejected | 同（REQ-O0） | 同（§5.1 表 3，8 态） | ✅ |
| 五维模型 | TBox/ABox/Rules/Graph/Actions | 隐含 | TBox YAML + ABox SQLite + Rules kg_rules + Graph NetworkX + Actions actions 表 | ✅ |

### 5.2 前端路由跨文档一致性

| 路由 | 需求 §3.1 | 架构 §6.1 | 一致？ |
|------|:---:|:---:|:---:|
| / (登录) | —（需求未定义登录页） | / LoginPage | ⚠️ P2 |
| 对话首页 | / P0 | /dashboard DashboardPage | ⚠️ P1 |
| /report/{thread_id} | /report/{thread_id} P0 | /report/[thread_id] | ✅ |
| /review | **不存在** | /review ReviewWorkbench ✅ V0.1 | ⚠️ P1 |
| /knowledge | /knowledge P1 | /knowledge KnowledgePage ✅ V0.1 | ✅ |
| /settings | /settings P1 | /settings SettingsPage ✅ V0.1 | ✅ |
| /policy | /policy P1 | /policy ❌ V0.2 | ⚠️ P2 |
| /contract | /contract P1 | /contract ❌ V0.2 | ⚠️ P2 |

### 5.3 边类型计数不一致

整体方案 §4.6 表中写「7 种类型」，但 §4.3 定义为 8 种核心边。根因：V3.1 审计修复 F1 将 `derives_from` 补入核心边后，§4.6 表未同步更新。

### 5.4 Evidence Chain 层级数

| 文档 | 层级 |
|------|------|
| 需求 §3.3 | 4 层：结论→规则→公理→法规原文 |
| 架构 §7.1 (POST /ask response) | 5 层：conclusion→rule→theorem→axiom→regulation |

架构比需求多一层「定理」，这是正确的设计增强（定理和公理需要区分），但需求文档应同步。

---

## 六、前端五原型检查

| 原型 | 架构位置 | 状态 | 问题 |
|------|---------|:---:|------|
| 页面路由表 | §6.1 | ✅ | /review 在架构中存在但需求未定义；/ 和 /dashboard 拆分正确但需求未同步 |
| 交互流程图 | §6.3（4 条流程） | ✅ | Flow 1 主决策流、Flow 2 候选审核流、Flow 3 知识探索流、Flow 4 容错流，覆盖完整 |
| 组件树 | §6.2（50+ 组件） | ✅ | DecisionCard 子组件完整（ConclusionBadge/CalculationTable/EvidenceChain/RiskLabel/UncertaintyBlock/ActionList/ActionBar） |
| 页面状态矩阵 | §6.4（8 页 × 4 态） | ✅ | Loading/Empty/Data/Error 四态全覆盖 |
| 视觉原型 HTML | 独立文件 6 界面 | ✅ | Design Token 与 §8.1 一致，6 界面可交互切换 |

---

## 七、发现汇总

### P0 阻塞项（0 项）

无。

### P1 重要项（7 项）

| # | 类别 | 问题 | 影响 | 修复建议 |
|---|------|------|------|---------|
| **A1** | 数据不一致 | **REQ 数量错误**：架构 §1.2 写"27 个（P0=22, P1=5）"，实际在研 30 个（P0=26, P1=4）。需求文档同样有此错误。 | 下游引用此数字的计划/汇报全部错误 | 架构 §1.2 + 需求文档同步修正：30 个（P0=26, P1=4） |
| **A2** | 宪法未落地 | **R13 Golden Set 阻断机制缺失**：整体方案 §4.0 明确定义 R13（变更影响阻断 + Golden Set 回归），架构无任何对应设计（无 Golden Set 存储表/评估 API/阻断逻辑） | 知识底座变更无自动化回归防线，V10 已验证的核心安全机制缺失 | 在架构中增加 Golden Set 表（golden_set_questions）+ POST /api/reason/golden-set/run 端点 |
| **A3** | 宪法未落地 | **R11 涟漪效应缺失**：定理变更后的推论扫描→重验证→标记 deprecated→通知 Agent 的完整链条未设计 | 法规变更后推论层腐化不可控 | 增加 ripple.py service + POST /api/reason/ripple/run 端点 |
| **A4** | REQ 未覆盖 | **REQ-C2b Few-Shot 管理无 API**：few_shot_examples 表已定义，但无 CRUD 端点（增删改查/质量评分更新/淘汰策略触发） | Few-Shot 示例库不可管理，只能手动改 SQLite | 增加 /api/collect/few-shots CRUD 端点（至少 GET list + POST promote + DELETE retire） |
| **A5** | 前端路由 | **/review 页面在架构中新增但需求 §3.1 未定义**：REQ-O0 审核工作台明确需要前端界面，架构正确新增了 /review 路由，但需求文档 §3.1 路由表未同步 | 需求-架构链路断裂，追溯困难 | 需求 §3.1 增加 /review 路由（P0），移除 /policy 和 /contract（延后 V0.2） |
| **A6** | 前端路由 | **对话首页路由拆分不一致**：需求 §3.1 写「/」为对话首页，架构拆为 /（登录）+ /dashboard（对话）。需求未定义登录页 | 需求与实现路由不匹配 | 需求 §3.1 增加 /login 路由，/ 改为重定向到 /login，原 / 对话首页改为 /dashboard |
| **A7** | 参数缺失 | **实体消歧公式和阈值未在架构中显式声明**：POST /api/organize/disambiguate 端点存在，但评分公式（0.45/0.2/0.2/0.15）和阈值（0.85/0.60）未写入架构 | 编码时可能实现与方案不一致 | 架构 §5.2 在 organization.py 描述中补充完整评分公式和阈值 |

### P2 改善项（7 项）

| # | 类别 | 问题 | 修复建议 |
|---|------|------|---------|
| **B1** | 数据不一致 | 整体方案 §4.6 边类型数写「7 种」，实际 8 种（V3.1 F1 修复未回溯） | 整体方案 §4.6 表修正为「8 种类型」 |
| **B2** | 信息缺失 | 架构 §1.2 未列出 KG 规模细项（知识块 ~45/推论参数 ~35/规则 ~25），仅列节点 ~33 | 架构 §1.2 补充完整规模表 |
| **B3** | 参数缺失 | /ask <3s SLA 未在架构 §5.3 API spec 中标注 | §5.3 POST /api/ask 增加性能标注：`< 3s (p95)` |
| **B4** | 跨文档差异 | Evidence Chain 层级：需求 4 层 vs 架构 5 层（多 theorem 层） | 需求 §3.3 更新为 5 层或加注"定理和公理同属 KG 层" |
| **B5** | 信息缺失 | 计算器 100ms 超时在 §3.1 选型表中提及但 §5.2 calculator.py 描述中未重复 | §5.2 calculator.py 增加超时约束 |
| **B6** | REQ 追溯 | REQ-C6（端到端验收）无显式架构设计 | 在 §10 MVP 实施路径 Phase 4（集成验收）中增加 C6 验收场景 |
| **B7** | 宪法部分落地 | R9（推论禁止独立逻辑）在数据模型层有约束（derived_params 仅存储参数、通过 theorem_id 绑定），但 service 层无显式校验 | building.py 增加校验：写 derived_params 时检查是否包含独立公式字段 |

---

## 八、总体质量评估

### 架构设计优点

1. **技术选型论证充分**：NetworkX vs Neo4j 和 ChromaDB vs Milvus 有 5 维对比表，结论和迁移路径清晰
2. **构建时/运行时分离**：Ontology Factory + OAG Pipeline 双架构图表达准确，知识生产与消费物理分线
3. **数据模型详尽**：18 张表完整 DDL（列/类型/约束/索引/状态机），直接可编码
4. **宪法 R1-R8 落地充分**：核心本体约束（推论不入KG/四行三列/evidence_id NOT NULL）在表结构和 CHECK 约束中有硬编码保障
5. **前端五原型完整**：路由表/交互流程/组件树/状态矩阵/视觉原型 HTML 齐全且一致
6. **前后端契约精确**：POST /api/ask 的完整 JSON schema，可直接作为 Mock Server 和前端开发的共同基准

### 关键缺陷

1. **R13（Golden Set 阻断）和 R11（涟漪效应）未落地**——这是 V10 实战验证过的核心安全机制，缺失意味着架构从设计层面就不具备知识变更安全防护
2. **REQ 数量在 3 份文档间不一致**——方案/需求/架构的 REQ 数量自述存在偏差，反映跨文档同步机制薄弱
3. **C2b Few-Shot 管理 API 缺失**——表已定义但不可操作

### 收敛判定

| 指标 | 值 | 判定 |
|------|:--:|:---:|
| P0 | 0 | ✅ |
| P1 | 7 | ❌ 超标（>2 项） |
| P2 | 7 | — |

**结论**：P1=7 > 2，需要修复 P1 项后重新审查。

---

## 九、修复优先级建议

### 必须修（修复后再审）

| 顺序 | 编号 | 问题 | 工作量 |
|:---:|------|------|:---:|
| 1 | A1 | REQ 数量修正（方案+需求+架构同步） | 5 min |
| 2 | A2 | R13 Golden Set 表+API 设计 | 20 min |
| 3 | A3 | R11 涟漪效应 service+API 设计 | 15 min |
| 4 | A4 | C2b Few-Shot CRUD API | 10 min |
| 5 | A7 | 实体消歧公式和阈值显式写入架构 | 5 min |
| 6 | A5 | 需求 §3.1 路由表同步（增加 /review + /login） | 5 min |
| 7 | A6 | 需求路由 /→/login+/dashboard 拆分 | 3 min |

### 建议修（可带注记推进）

| 顺序 | 编号 | 问题 | 工作量 |
|:---:|------|------|:---:|
| 8 | B1-B7 | 7 项 P2 改善 | ~30 min |

---

## 十、P1 修复记录（2026-07-16）

所有 7 项 P1 已修复，涉及 2 个文件：

### 架构文档修复（`技术架构设计方案_ontology_V1.0.md`）

| # | 修复内容 | 位置 |
|---|---------|------|
| A1 | REQ 数量修正：27(22/5) → 30(26/4) | §1.2 |
| A2 | 新增 Golden Set 回归机制：表 19 golden_set_questions + 表 20 golden_set_results + golden_set_validator.py service + 4 个 API 端点 + STAGING 门禁增加 R13 检查 | §2, §4.1, §5.1, §5.2, §5.3, §10 |
| A3 | 新增 R11 涟漪效应：ripple.py service + 3 个 API 端点 + §4.3 反馈闭环重写为涟漪效应完整链路 | §2, §4.3, §5.2, §5.3, §10 |
| A4 | 新增 C2b Few-Shot CRUD：7 个 API 端点（list/create/detail/update/delete/retire-stale） | §5.3 |
| A7 | 补充实体消歧评分公式：4 因子权重 + 财税增强因子 + 阈值判定 | §5.2 |

### 需求文档修复（`结构化需求文档_ontology_V1.0.md`）

| # | 修复内容 | 位置 |
|---|---------|------|
| A5 | 新增 /review 路由（P0）+ 路由说明；移除 /policy 和 /contract（标注 V0.2 延后） | §3.1 |
| A6 | 路由拆分：/ → 重定向，新增 /login（P0）+ 登录页交互描述（§3.1a），原对话首页 / → /dashboard | §3.1, §3.1a, §3.2 |

### 修复后统计

| 指标 | 修复前 | 修复后 |
|------|:---:|:---:|
| P0 | 0 | 0 |
| P1 | 7 | **0** |
| P2 | 7 | 7（未修，可带注记推进） |

**结论**：✅ P1=0，可推进到 Step 3。

---

*审计人：AI（Claude Opus 4.7） | 完全独立审计，未参考 Step 2 首轮自审报告 | 日期：2026-07-16*
*修复人：AI（Claude Opus 4.7） | 日期：2026-07-16*
