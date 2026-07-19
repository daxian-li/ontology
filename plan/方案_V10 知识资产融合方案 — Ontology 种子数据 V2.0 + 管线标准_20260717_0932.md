# V10 知识资产融合方案 — Ontology 种子数据 V2.0 + 管线标准落地

**日期**：2026-07-17
**范围**：管线标准落地（治本）+ 种子数据重构（治标）

---

## 依赖关系声明

**OOE 运行时零依赖 V10。**

V10 在本计划中扮演两个角色，都是**一次性**的：

| 角色 | 怎么用 | 用完后 |
|------|--------|--------|
| **设计参考** | V10 的 prompt、检查规则、审核逻辑 → 移植改写为 OOE 自己的代码文件 | V10 脚本不再需要，OOE 独立运行 |
| **数据源** | V10 的 `eval.db` → 一次性提取精选节点和边 → 写入 OOE 的 `seed_data.py` | `eval.db` 不再引用，`tools/extract_v10_seed.py` 归档或删除 |

类比：读一本参考书写自己的书。书出版了，参考书放回书架——书的内容是自己写的，不依赖参考书。

---

## 核心认知

OOE V3.0（`docs/整体方案_ontology_V3.0.md`）是本项目的**宪法**，定义了完整的本体标准体系：

（后续内容不变）
- 13 条宪法规则（R1-R13）、五维模型（§4.1）、10 实体类型（§4.2）、8 核心边（§4.3）
- 知识可信度三层 + 四行三列铁律（§4.4）、域→簇→块组织（§4.5）
- 知识治理链：候选→暂存→生产（§4.8）、五层提取架构（§4.9）

但代码实现滞后于设计——`building.py:30` 的 LAYER_PROMPT 只有 3 行，管线缺乏业务语义注入。

**关键发现**：OOE V3.0 已经多处引用 V10 的设计作为参考实现——§4.0 R9-R13 来自 V10 实战验证、§4.8.1 明确引用 A1-A7/T1-T7、§4.8.4 引用 V10.3 冲突评分器、§4.8.6 引用 V10 kg_validator.py。V10 的标准体系不是"要不要"的问题，而是"怎么落地"的问题。

---

## V10 资产兼容性判准（以 OOE V3.0 宪法为基准逐项对照）

### 判准原则

V10 和 OOE 的**哲学取向不同**：
- **V10**：数据驱动，从 152,807 条法规原文出发，自底向上建知识库。18 类 element_type 是对法规条款主题的分类
- **OOE V3.0**：知识驱动，从决策需求出发，自顶向下定义 10 种实体类型。R2 "公理仅来自法律"、R3 "定理仅来自推导" 定义了知识的法律位阶

**判准规则**：OOE V3.0 定义了"是什么"（WHAT），V10 提供了"怎么做"（HOW）。凡 V10 实现 OOE 原则的 → 移植；凡 V10 与 OOE 原则冲突的 → 不移植；凡 V10 和 OOE 在不同层级回答不同问题的 → 适配后移植。

### 逐项判准

| V10 资产 | V10 定义 | OOE V3.0 对应 | 层级关系 | 判准 |
|---------|---------|-------------|---------|:--:|
| **Pipeline F Prompt** | 公理=纯定义句式/不含条件词/≤15字/逐字引用法条；定理=引用公理的延伸规则/有 extension_type | §4.4 公理=法条原文，一字不改；定理=精确推导的计算公式+参数 | V10 prompt 是 OOE §4.9 Layer 1 的 LLM 提取实现 | ✅ **移植**，替换 OOE 的 3 行 LAYER_PROMPT，术语适配为 OOE 的 10 实体类型 + 8 核心边 |
| **C1-C7 公理检查** | 7 项正则+关键词程序化判断（排除条件词/行政程序/案例/并列/临时/特例） | R2 "公理仅来自法律" — 但无程序化执行机制 | C1-C7 是 R2 的**程序化执行器** | ✅ **移植**，新建 `axiom_checker.py`，实现 R2 的确定性检查；在 TierClassifier 中 LLM 判断前先跑 C1-C7 |
| **18+11 分类体系** | 18 ELEMENT_TYPES（纳税义务人/课税对象/计税依据…）+ 11 EXTENSION_TYPES（身份认定/程序义务/税率适用…） | §4.2 定义 10 实体类型（Regulation/TaxType/Enterprise/Scenario/Rule/Parameter/Action/Risk/Tenant/User） | **不同层级**：10 类型回答"这是什么知识对象"，18 类回答"这条法规讲什么主题" | ⚠️ **适配后移植**：作为 `kg_nodes.element_type` 字段的子分类，不替换 10 实体类型。关系：Regulation 节点可带 element_type="纳税义务人"，Rule 节点可带 extension_type="计算公式" |
| **A1-A7/T1-T7 审核规则** | 公理7条+定理7条+边4条自动审核规则 | §4.8.1 明确引用"参考 V10.2 A1-A7/T1-T7/E1-E4 规则"，四态判定系统已设计 | V3.0 **已规划**但代码未实现 | ✅ **移植**，直接在 `candidate_reviewer.py` 实现，这是 V3.0 设计但未落地的部分 |
| **Credibility 推导** | `_derive_credibility()`：绑定定理节点→theorem；绑定公理节点→theorem（不标 axiom）；无绑定→corollary | §4.4 四行三列铁律：axiom 只在 kg_nodes；blocks 只存 theorem/corollary | V10 代码是四行三列铁律的**算法化实现** | ✅ **移植**，在 `TierClassifier` 中实现 |
| **LLM 审核标准** | 6 条必须驳回（空洞/立法目的/生效废止/截断/名实矛盾/粒度不当）+ 4 条必须通过（完整自洽/独立可理解/名实一致/类型匹配） | §4.9 Layer 2 交叉验证设计了 validated/flagged/rejected 三态但未给具体 LLM 审核 prompt | V10 标准是 G5 质量门（R10）的**具体执行标准** | ✅ **移植**，作为 `SchemaValidator` 中 LLM 审核子模块的 prompt |
| **冲突评分器** | 0-180 分模型：效力层级(100/80/50/20) + 提取质量(50/30/25) + 时效性(30/10) | §4.8.4 明确引用"参考 V10.3 entity_conflict_scorer.py，max 180 分模型" | V3.0 **已引用**但代码未实现 | ✅ **移植**，这是 V3.0 设计但未落地的部分 |
| **V10 红线 R1-R10** | 10 条规则（来源铁律/废止法规/推论绑定比例/质量门/FTS5 同步…） | §4.0 R9-R13 已吸收核心教训（推论禁止独立逻辑/五道闸门/涟漪效应/状态机/Golden Set），§4.8.7 双层红线系统已设计 | V10 的操作红线（R4/R6/R7/R8/R10）在 OOE 的 R9-R13 中已覆盖；纯操作红线可补充 | ⚠️ **部分移植**：操作层面红线（FTS5 同步/Chroma 写入规则/LLM 批处理限制）补入 SchemaValidator |

### 不移植的资产（判准：与 OOE 原则冲突或层级不匹配）

| V10 资产 | 不移植原因 |
|---------|-----------|
| V10 的 `relates_to` 边（占 88%） | OOE 定义了 8 种核心边 + 应用层边体系，V10 的泛化 relates_to 正是 OOE 要避免的问题 |
| V10 的 flat node_type（只有 axiom/theorem） | OOE 有五维模型和 10 实体类型，node_type 字段承载 axiom/theorem 分层，entity_type 承载 10 类型分类。V10 的混在一起不适用 |
| V10 的 Pipeline A/B/C/D 管线架构 | 与 OOE 的采集→梳理→建设→存储→推理 管线架构不同，OOE 已有自己的管线实现 |
| V10 的数据驱动建模哲学 | OOE 的 R1 "知识驱动优先" 明确拒绝数据驱动 |

---

## 实施步骤

### Phase 0：管线标准落地（治本——把 V3.0 设计落地为代码）

这是本次计划的核心新增部分。V3.0 定义了标准但代码未跟上，现在用 V10 的成熟实现来填补。

#### 0a. 移植 Pipeline F Prompt → 替换 LAYER_PROMPT

- 文件：[app/services/building.py](app/services/building.py#L30-L37)
- V10 来源：`/Users/huage/WorkBuddy/tax-coach-eval/scripts/extract_axioms.py`（158-310 行）
- **适配要点**（保持 OOE 术语体系）：
  - 实体类型用 OOE 的 10 种（非 V10 的 8 种泛化类型）
  - 边类型用 OOE 的 8 种核心边（非 V10 的 7 种）
  - 新增 `element_type` 子分类提示（18 类）+ `extension_type` 提示（11 种）
  - 保留 V10 的公理 5 条约束（纯定义句式/不含条件词/≤15字/逐字引用/附表处理）+ 定理 5 条自检规则
  - 输出格式改为 `{axioms, theorems, edges}` 三元组

#### 0b. 实现 C1-C7 公理程序化检查

- 新建 `app/services/axiom_checker.py`
- V10 来源：`/Users/huage/WorkBuddy/tax-coach-eval/web/mermaid_parser.py`（`is_axiom()` 函数，54-139 行）
- 功能：在 TierClassifier 调用 LLM 之前，先用正则+关键词做 7 项确定性检查
- 7 项全部通过 → 进入 LLM prompt 判断分层
- 任意不通过 → 自动降级为 theorem（不调 LLM，省 token 且确定性高）
- 集成位置：[app/services/building.py](app/services/building.py) TierClassifier，LLM 调用之前

#### 0c. 补充 18+11 子分类体系

- 文件：[data/schemas/tbox_entity_types.yaml](data/schemas/tbox_entity_types.yaml) + [app/models/kg_nodes.py](app/models/kg_nodes.py)
- 在 `kg_nodes` 模型中新增 `element_type` 字段（TEXT，可选，枚举 18 种）
- 在 `kg_nodes` 模型中新增 `extension_type` 字段（TEXT，可选，枚举 11 种，仅 theorem 使用）
- **不替换 OOE 的 10 实体类型**——element_type 是子分类，entity_type 是顶层分类
- 更新 `EXTRACTION_SYSTEM_PROMPT`（[app/services/collection.py:226](app/services/collection.py#L226)）中实体类型部分
- 注意：node_type（axiom/theorem）已有，新增的是 element_type 和 extension_type

#### 0d. 实现 A1-A7/T1-T7 自动审核规则

- 新建 `app/services/candidate_reviewer.py`
- V10 来源：`/Users/huage/WorkBuddy/tax-coach-eval/scripts/review_candidates.py`（472 行）
- V3.0 设计对应：§4.8.1 四态判定系统，明确引用 A1-A7/T1-T7/E1-E4
- 规则引擎逻辑：全规则匹配 → auto_approved / pending_review / pending_arbitration
- 关键设计（来自 V10）：**没有自动拒绝规则**——误杀比误放代价大，拒绝仅由人工操作

#### 0e. 实现 Credibility 推导算法

- 文件：[app/services/building.py](app/services/building.py) TierClassifier 类中新增 `_derive_credibility()` 方法
- V10 来源：`/Users/huage/WorkBuddy/tax-coach-eval/web/question_bank.py`（`_derive_credibility()`，1485-1512 行）
- 铁律：block 绑定定理→theorem；绑定公理→theorem（不标 axiom）；无绑定→corollary
- 对应 V3.0 §4.4 四行三列铁律：axiom 唯一合法位置是 kg_nodes.node_type

#### 0f. 扩充 SchemaValidator

- 文件：[app/services/building.py](app/services/building.py) SchemaValidator
- 从当前 4 条规则扩充至 12+ 条：
  - 保留：domain_id+label 必填、axiom 需 legal_ref、theorem 需 derives_from、孤儿节点检测
  - 新增：C1-C7 入库前检查、18 项 block_type×node_type 相容矩阵（V3.0 §4.8.6 V3）、FTS5 同步检查、credibility_level 非空检查（默认 corollary）
  - 新增 LLM 审核子模块：6 reject + 4 pass 标准

---

### Phase 1：模型层改造

1. **KnowledgeBlock 模型增加 `credibility` 字段**
   - 文件：[app/models/knowledge_blocks.py](app/models/knowledge_blocks.py)
   - 新增：`credibility = Column(String(20), nullable=False, default="corollary")`
   - 重建 SQLite（MVP 阶段数据可丢弃）

2. **KgNode 模型增加 `element_type` + `extension_type` 字段**
   - 文件：[app/models/kg_nodes.py](app/models/kg_nodes.py)
   - 新增：`element_type = Column(String(50), nullable=True)`（18 类枚举）
   - 新增：`extension_type = Column(String(50), nullable=True)`（11 类枚举，仅 theorem）

3. **创建 raw_materials 证据源记录**（15-20 条法规原文引用）

---

### Phase 2：V10 管线运行 B5/B9

4. **修复 V10 Pipeline C bug**：`knowledge_blocks` 表缺少 `domain_id` 列
5. **运行 V10 管线 A**（法规消费）：B5 有 7,327 条未处理法规、B9 有 3,515 条
6. **运行 V10 管线 B**（文章/案例消费）：B5 有 5,143 篇、B9 有 1,715 篇
7. **运行 V10 管线 C**（规则提取）：修复 bug 后按 domain 过滤
8. **运行 V10 管线 D**（洋葱标注）：全量跑后按 B5/B9 筛选
9. 从生成结果中精选 B5/B9 节点（~12 个）

---

### Phase 3：V10 存量数据提取

10. 编写一次性脚本 `tools/extract_v10_seed.py`
    - 连接 V10 `eval.db`，只读
    - 筛选 xiyou_import 源的 axiom/theorem（限 B1/B2/B3 域 + 有子图）
    - 提取四类有用边（sourced_from/constrains/depends_on/contradicts）
    - 提取关联知识块和规则
    - 列名转换（V10 → ontology schema），包括 element_type 映射

---

### Phase 4：人工筛选 + 内容创建

11. 从 V10 候选精选 30 个节点（按子图映射到 6 场景）
12. 手工创建 10 个 Actions（覆盖 6 场景，V10 无此数据）
13. 手工创建 3 个企业档案
14. 精选 36 个知识块 + 创建 24 个知识块
15. 构建核心边（derives_from 须手工建 ~30 条，这是 V10 最缺的边类型）
16. 缩短节点标签

---

### Phase 5：seed_data.py 重写

17. 重写 [data/seed_data.py](data/seed_data.py)
    - 插入顺序：raw_materials → 租户/用户/企业 → 公理 → 定理 → 边 → 知识块 → 参数 → 规则 → Actions
    - 公理绑定 `evidence_id` + `element_type`
    - 定理绑定 `derives_from` + `extension_type`
    - 知识块绑定 `credibility` + `node_id`

---

### Phase 6：前端修复

18. [OntologyCanvas.tsx:208](frontend/src/components/knowledge/OntologyCanvas.tsx#L208)：标签截断 8→12 字符
19. [OntologyCanvas.tsx:216](frontend/src/components/knowledge/OntologyCanvas.tsx#L216)：节点类型英文→中文
20. [OntologyCanvas.tsx:171](frontend/src/components/knowledge/OntologyCanvas.tsx#L171)：边标签英文→中文
21. SVG viewBox：800x600 → 1000x700

---

### Phase 7：验证

22. 跑 B4 架构合规检查（13 条铁律逐条验证）
23. `pytest app/tests/ -v`（确保 89 tests 通过）
24. 启动前端 `/knowledge` 页面目视检查图谱渲染

---

## 不改的范围

- 不改造 OOE 管线架构（采集→梳理→建设→存储→推理的骨架不变，只增强业务语义）
- 不迁移 V10 的 152K raw_materials
- 不建 Golden Set 全量 300 题（框架就绪，题目后续补）
- 不引入 V10 的数据库（ontology 用独立 SQLite）
- **不以 V10 的 18 类 element_type 替换 OOE 的 10 实体类型**（一个是子分类，一个是顶层分类）

## V10 Pipeline C 已知 Bug

`scripts/v10_extract_rules.py` 的 `--domain` 参数会失败，因为 `knowledge_blocks` 表缺少 `domain_id` 列。Phase 2 运行前需先修复。

## 关键文件

| 文件 | 动作 | Phase |
|------|------|:----:|
| [app/services/building.py](app/services/building.py) | 替换 LAYER_PROMPT + 新增 _derive_credibility + 扩充 SchemaValidator | 0a/0e/0f |
| `app/services/axiom_checker.py` | **新建**：C1-C7 程序化检查（正则+关键词） | 0b |
| [app/models/kg_nodes.py](app/models/kg_nodes.py) | 新增 element_type + extension_type 字段 | 0c/1 |
| [data/schemas/tbox_entity_types.yaml](data/schemas/tbox_entity_types.yaml) | 补充 18+11 子分类体系 | 0c |
| [app/services/collection.py](app/services/collection.py) | 更新 EXTRACTION_SYSTEM_PROMPT | 0c |
| `app/services/candidate_reviewer.py` | **新建**：A1-A7/T1-T7 审核规则引擎 | 0d |
| [app/models/knowledge_blocks.py](app/models/knowledge_blocks.py) | 增加 credibility 字段 | 1 |
| `tools/extract_v10_seed.py` | **新建**（一次性脚本） | 3 |
| [data/seed_data.py](data/seed_data.py) | 重写 | 5 |
| [frontend/src/components/knowledge/OntologyCanvas.tsx](frontend/src/components/knowledge/OntologyCanvas.tsx) | 显示修复 | 6 |
| `/Users/huage/WorkBuddy/tax-coach-eval/data/eval.db` | 只读数据源 | 2/3 |
