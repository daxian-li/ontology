# V10 数据迁移至 OOE 分析报告与方案

## 一、背景与上下文

- **V10 (tax-coach-eval)**：AI 原生知识体系方案的实施引擎。消费了 152,807 条原材料，产出 5,227 个 KG 节点（1,421 axiom + 3,806 theorem）、3,580 条边、4,683 个 knowledge_blocks、2,222 条 kg_rules。三视角正交融合模型（业务身份 × 技术属性 × 可信度层级）。
- **OOE (ontology)**：新一代产品化本体引擎。五维模型（TBox/ABox/Rules/Graph/Actions），13 条宪法规则，YAML Schema 驱动的实体分类，BFS 图推理，6 种 Action 类型作为决策链最后一环。
- **已做工作**：`data/seed_v10_data.py` 从 V10 提取了 100 axioms + 174 theorems 并转成了 OOE 格式（但未全量加载）。`docs/V10实体归一继承方案.md` 定义了代码/基础设施层的继承策略，但不涉及全量数据迁移。
- **当前 OOE 规模**：436 节点 + 165 边。全部来自种子数据 + 一次管线试跑（增值税法）。

## 二、数据差异深度分析

### 2.1 Schema 差异

| 维度 | V10 (eval.db) | OOE (oo.db) |
|------|-------------|------------|
| PK | TEXT node_id（如"2012年印花税票面值_ZGF"） | INTEGER AUTOINCREMENT |
| 主名称列 | `name` | `label` |
| 内容列 | `content` | `definition` |
| 可信度 | `node_type`（仅 axiom/theorem 两种） | `node_type`（7 种，含 regulation/tax_type/scenario/risk 等） |
| 业务分类 | `element_type`（17 种） | `element_type`（18 种）+ `extension_type`（11 种） |
| 效力层级 | 无独立列 | `authority_level`（L1/L2/L3/L4） |
| 生命周期 | 无 | `decay_status`（active/watch/superseded）+ `superseded_by` FK |
| 边引用 | TEXT from_node_id / to_node_id | INTEGER source_id / target_id（FK 约束） |
| 边类型 | 7 种（88% relates_to） | 12 种（8 核心+4 应用层） |
| 溯源 | 弱（仅 legal_ref 文本） | 强（evidence_id FK → raw_materials） |

### 2.2 数据质量差异

| 指标 | V10 | OOE 要求 | 结论 |
|------|-----|---------|------|
| element_type 填充率 | **26%**（3,877/5,227 为 NULL） | 100%（分类体系核心维度） | **不满足** |
| node_class 填充率 | **36%**（1,881/5,227 有值） | N/A（OOE 无此字段） | 可丢弃 |
| subgraph 填充率 | **53%**（2,776/5,227 有值） | N/A（OOE 无此字段） | 可丢弃 |
| 边语义强度 | **88% relates_to**（弱语义） | 需要 derives_from 作为推理链主干 | **不满足** |
| 孤立节点 | **36%**（1,868/5,227） | 应 < 10% | **不满足** |
| content 质量 | 90% 有内容，但 534 个节点 name+content 均为空 | 必须 label + definition 齐全 | 部分不满足 |
| 可信度标注 | axiom/theorem 二分，但 source=law_extract 的 1,600 个节点中可能有标注不准 | C1-C7 程序化检查 + LLM 分层 | 需重新验证 |
| HCC 高分条目 | 571 条（分数 4，策略可追溯） | — | 高质量子集，可优先迁移 |

### 2.3 设计哲学差异

| 方面 | V10 | OOE |
|------|-----|-----|
| 本体定位 | 知识底座，偏向查询/检索 | 决策引擎，偏向推理/行动 |
| 分类方式 | 事后标注（先建节点再打标签） | 事前约束（Schema 驱动，建节点时必须填 element_type） |
| 边的作用 | 关联导航为主 | BFS 推理链（derives_from 是第一号位边） |
| 规则存储 | kg_rules 独立存储，32% 有 theorem_ids 反向链接 | 规则与节点通过 Graph 层双向绑定 |
| 溯源要求 | 弱（文本引用 legal_ref） | 强（整数 FK 引用 raw_materials.id，需 has_evidence 边） |
| 企业本体 | 无（无企业表） | 有（enterprises 表 + ABox 概念） |
| 行动层 | 无 | 有（6 种 Action 类型，决策链最后一环） |

## 三、该不该迁——逐项判断

### 3.1 kg_nodes：选择性迁移，不是全量灌入

| 子集 | 数量 | 判断 | 原因 |
|------|------|------|------|
| 有 element_type + content 非空 | ~1,200 | **可以迁** | 分类信息完整，内容可用 |
| 有 content 但 element_type 为 NULL | ~2,900 | **补充分类后可迁** | 需要 LLM 批量补充 element_type（成本可控，17 选 1） |
| content+name 均为空 | 534 | **不迁** | 无内容的占位节点 |
| node_class 为 IndexNode | 57 | **不迁** | 推理起始节点/索引节点，V10 特有，OOE 不需要 |

**结论**：可迁移约 4,100 个节点（补充 element_type 后），约 530 个直接丢弃。

### 3.2 kg_edges：不迁现有边，重新构建

V10 的 3,580 条边中 88% 是 `relates_to`——弱语义关联，无法支持 OOE 的 BFS 推理链。而 OOE 最需要的 `derives_from`（推理链主干边）在 V10 中根本不存在。

**结论**：边的连接信息可作为参考（哪些节点之间有关联），但不应直接迁移。应在 OOE 中通过 EdgeCreator 重新构建 typed edges。核心思路：
- 同域内 axiom → theorem 自动建 derives_from（基于法律引用匹配）
- 同法规内的节点自动建 sourced_from → regulation

### 3.3 kg_rules：可迁移，但需重新绑定

V10 的 2,222 条规则中有 1,453 条来自 law_extract（法规提取），有具体的 IF-THEN 内容。但只有 32% 有 theorem_ids 反向链接到 kg_nodes。

**结论**：迁移 kg_rules 文本内容（condition + conclusion），但 theorm_ids 需在新 OOE 节点 ID 体系中重新绑定。

### 3.4 knowledge_blocks：可迁移，作为推论层种子

4,683 条 blocks 全部 source=corollary，与 OOE 的推论层概念一致。84% 引用 kg_nodes。

**结论**：可整体迁移，但 kg_node_ids 引用需随节点重映射更新。

### 3.5 axiom_candidates / theorem_candidates：高价值，但不应迁

V10 的 771 + 1,244 个候选包含完整的双模型提取和审核历史。但这些是 V10 管线产物，不是 OOE 管线产物。

**结论**：不迁。如果 OOE 重新跑管线（用 V10 的 raw_materials），会自然产生新的 candidates。但 candidate review 的规则（A1-A6/T1-T7/E1-E4）已在继承方案中规划移植。

### 3.6 raw_materials：分类施策

V10 的 152,807 条 raw_materials 中，material_id 是自动生成的（`RM_EXCEL_xxx`），与 `regulation_decay_status.regulation_number`（法规文号，如"国税发[2009]2号"）无法直接 JOIN。需要通过标题/正文提取法规文号后关联废止表。

#### 3.6.1 法规（regulation，85,956 条）

**有效法规过滤机制**：

`regulation_decay_status` 表维护了 55,316 条法规的废止状态：

| decay_status | 数量 | 含义 | 处理方式 |
|-------------|------|------|---------|
| `repealed` | 29,668 | 全文废止 | **排除** |
| `expired` | 1,260 | 已失效 | **排除** |
| `partial` | 10,844 | 部分废止 | **保留**（部分条款仍有效） |
| `likely_repealed` | 13,544 | 可能废止（时效推断） | **保留但标记低优先级** |
| 不在表中 | ~30,640 | 未检测到废止标记 | **保留**（默认有效） |

过滤后**有效法规约 55,000+ 条**（含 partial 和 likely_repealed），排除约 30,928 条确认废止/失效的法规。

**结论**：需要过滤后作为 OOE 管线输入源。不在 `regulation_decay_status` 中且 status 为 repealed/expired 的才排除。

#### 3.6.2 实操文章（article，62,704 条）

抽样显示文章内容为：会计处理规范、税收优惠政策解读、税务筹划方案、汇算清缴指南等。**平均 2,500+ 字符，质量较高。**

**对 OOE 的价值**：

| OOE 维度 | 文章能贡献什么 | 匹配度 |
|---------|-------------|:--:|
| **Actions** | 文章天然包含操作步骤、时限、材料清单——正是 OOE 最弱的一环 | ★★★★★ |
| Rules | 从文章中可提取 IF-THEN 判断逻辑和计算规则 | ★★★★ |
| ABox | 场景化的法规解释 → knowledge_blocks (corollary) | ★★★★ |
| Graph | 文章引用的法规文号 → 可建立 sourced_from 边 | ★★★ |

**结论**：**引入，但筛选后分批**。优先引入：
1. 含操作步骤/时限/材料清单的实操指南（→ Actions）
2. 含税率/扣除率/限额值的计算类文章（→ derived_params + Rules）
3. 含会计处理与税务处理差异对比的文章（→ knowledge_blocks）

#### 3.6.3 案例（case，4,117 条）

抽样显示为真实税务稽查案例：偷税案、虚开发票案、稽查处理决定书等。**天然的风险素材。**

| OOE 维度 | 案例能贡献什么 | 匹配度 |
|---------|-------------|:--:|
| **Risk** | 违法事实 + 后果（补税+罚款+滞纳金）→ risk nodes | ★★★★★ |
| Scenario | 真实业务场景 → scenario nodes | ★★★★ |
| ABox | 案例摘要 → knowledge_blocks (example 类型) | ★★★ |

**结论**：**引入**。限于 4,117 条，体量可控。每个案例可提取为 1-2 个 risk/scenario 节点。

#### 3.6.4 指南（guide，30 条）

数量极少，疑似精选内容。

**结论**：**全部引入**，无需筛选。

## 四、推荐方案：先试点，再全量

整体分两阶段：**试点验证**（B1 域 200 节点 + 20 法规 + 20 文章）→ **全量推广**（四步融合）。

### 阶段一：B1 域试点（1-2 天）

**试点范围**：

| 项目 | 试点数量 | 全量数量 | 选取规则 |
|------|:--:|:--:|------|
| kg_nodes | 200（100 axiom + 100 theorem） | ~4,500 | B1 域，有 element_type 的优先，覆盖 18 种 element_type |
| 有效法规 | 20 条 | ~55,000 | B1 域，排除 repealed/expired，优先 L1/L2 |
| 实操文章 | 20 条 | ~15,000 | 含"申报/填报/备案/留存/时限/材料"等 Action 关键词 |
| 案例 | 5 条 | 4,117 | 增值税相关案例 |

**试点目标**：
1. 验证 schema mapping 字段映射的完整性（无缺失、无类型错误）
2. 验证 element_type 补全准确率 ≥ 90%
3. 验证 C1-C7 公理检查器在真实 V10 数据上的表现
4. 验证文章→Action 提取的可行性（人工评估可用性 ≥ 80%）
5. 估准 LLM 成本和时间，为全量推广提供参数
6. 发现并修复工具链 Bug，避免全量时反复返工

**试点步骤**：

```
试点第〇步（30min）：手工选取 B1 域试点数据
  ├── 从 V10 选 200 nodes（B1 域，100 axiom + 100 theorem）
  ├── 从 V10 选 20 条有效法规原文（B1 域，排除 repealed/expired）
  ├── 从 V10 选 20 条实操文章（含 Action 关键词）
  ├── 从 V10 选 5 条案例（增值税相关）
  └── 输出：试点原料包 JSON

试点第一步（30min）：节点迁移
  ├── 200 nodes schema mapping → OOE kg_nodes
  ├── 建立 node_id 映射表
  ├── 推断 authority_level
  └── 验证：字段完整性检查、无重复 label+domain_id

试点第二步（1h）：补全分类 + 重建边
  ├── LLM 补全 element_type（NULL 的部分）
  ├── 重建 sourced_from + derives_from 边
  ├── 运行 C1-C7 复查所有 axiom
  ├── 运行 StagingGate V1-V4
  └── 验证：人工抽检 20 个 element_type 补全结果

试点第三步（2h）：管线试跑
  ├── 20 条法规 → DocumentParser → Extract → Classify → Build
  ├── 20 条文章 → ActionExtractor（新分支）
  ├── 5 条案例 → Risk/Scenario 提取
  ├── 管线产出与迁移节点语义去重
  └── 验证：人工评估 Action 可用性、冲突处理正确性

试点总结（30min）：
  ├── 各步骤成功率统计
  ├── LLM 成本和时间统计
  ├── 工具链 Bug 清单
  └── 决策：Go/No-Go 全量推广
```

**试点成功标准（全部达标才进全量）**：

| 检查项 | 标准 | 验证方式 |
|--------|------|---------|
| Schema mapping 完整性 | 0 缺失字段、0 类型错误 | 自动校验脚本 |
| element_type 补全准确率 | ≥ 90% | 人工抽检 20 条 |
| C1-C7 复查 | axiom 通过率 ≥ 80% | 自动运行 |
| StagingGate V1-V4 | 全部通过 | 自动运行 |
| 迁移节点与管线产出冲突率 | < 5%（语义去重后无重复） | ChromaDB 余弦相似度检查 |
| 文章→Action 可用性 | ≥ 80% | 人工评估 20 条 Action |
| 现有 436 节点 | 0 损坏/覆盖 | 自动对比 hash |

### 阶段二：全量四步融合（试点通过后）

试点验证通过后，按以下四步推进全量。

### 第〇步：原料准备（前置，不修改 oo.db）

**目标**：从 V10 152,807 条原料中筛选出有效输入，准备好 feed 给 OOE 管线的原料池。

**具体做法**：
1. 提取法规文号 → 关联 `regulation_decay_status` → 排除 repealed + expired → 产出有效法规清单
2. 有效法规原文去重（同一法规可能被多次采集，取最新/最完整的版本）
3. 文章筛选：优先提取含操作步骤、时限、材料清单的实操指南类文章
4. 案例：全部保留
5. 指南：全部保留

**产出**：三个原料池
- 有效法规：~55,000 条（排除 ~31K 废止/失效）
- 精选文章：~15,000-20,000 条（优先 Actions 相关）
- 案例+指南：~4,147 条（全量）

### 第一步：节点迁移（schema mapping）

**目标**：将 V10 的 5,227 kg_nodes 迁移至 OOE

**具体做法**：
1. 编写迁移脚本 `tools/migrate_v10_nodes.py`
2. Schema mapping：
   - `name` → `label`
   - `content` → `definition`
   - `node_type` → `node_type`（仅迁移 axiom/theorem）
   - `element_type` → `element_type`（V10 已有的直接映射，NULL 的第二步补）
   - `legal_ref` → `legal_ref`
   - `domain_id` → `domain_id`
   - 新增 `source_batch_id = 'v10-migration'`
   - 新增 `authority_level`：从 legal_ref 推断（含"法"→L1，含"条例"→L2，含"公告/通知"→L3，其他→L4）
3. 建立映射表 `{v10_node_id (TEXT): ooe_node_id (INTEGER)}`
4. 过滤：丢弃 content+name 均为空的 534 个节点，丢弃 IndexNode 类节点（57 个）

**产出**：~4,500 个 OOE kg_nodes + node_id 映射表

### 第二步：补全分类 + 重建边

**目标**：让迁移过来的节点达到 OOE 质量标准

**具体做法**：
1. LLM 批量补全 element_type：
   - 对 element_type 为 NULL 的 ~2,900 个节点，根据 label + definition 推断 18 种 element_type 之一
   - 每批 20 条，约 145 批
2. 重建边：
   - sourced_from：legal_ref 匹配 regulation 节点 → 自动建边
   - derives_from：theorem 的 legal_ref 与 axiom 的 legal_ref 有交集 → 自动建边
3. 运行 C1-C7 公理检查器验证 axiom 标注准确性
4. 运行 StagingGate V1-V4 校验

**产出**：~4,500 个完整标注的节点 + typed edges

### 第三步：管线重跑 + 原料消费

**目标**：用 OOE 管线处理第〇步准备的原料池，产出原生节点和 Actions。

**具体做法**：

1. **法规管线**（用 ~55,000 有效法规）：
   - 分批 feed 入 OOE 管线的 DocumentParser → Extract → Dedup → Classify → Build
   - 产出 axiom + theorem 节点 + sourced_from/derives_from 边
   - 与迁移节点通过 ChromaDB 语义去重合并
   - 冲突时 OOE 管线产出优先（经过 C1-C7 + 完整分类）

2. **文章管线**（用精选文章）：
   - Feed 入 OOE 管线，但分类路由不同于法规：
     - 含操作步骤的文章 → 提取 Actions（type + trigger + steps + deadline + authority）
     - 含计算规则的文章 → 提取 Rules（IF-THEN） + derived_params
     - 含政策解读的文章 → 提取 knowledge_blocks（corollary）
   - 实际上是 OOE 管线的**新分支**：采集 → ActionExtractor / RuleExtractor

3. **案例管线**（用 4,117 案例）：
   - 提取 risk nodes（违法事实 + 后果 + 风险等级）
   - 提取 scenario nodes（业务情境描述）

**产出**：
- 法规管线：扩充 TBox axiom/theorem → 预估 8,000-12,000 节点
- 文章管线：~200-500 Actions + ~500-1,000 Rules + 推论 blocks
- 案例管线：~1,000-2,000 risk + scenario 节点

### 各类型原料的消费优先级

| 优先级 | 原料类型 | 数量 | 产出价值 | 原因 |
|:--:|---------|------|---------|------|
| P0 | 有效法规 | ~55,000 | axiom + theorem 节点 | TBox 基础，没有法规本体就没有决策能力 |
| P1 | 精选文章（实操指南） | ~15,000 | **Actions** + Rules + corollaries | OOE 最弱的一环（Actions 0→1），文章的杠杆效应最大 |
| P2 | 案例 | 4,117 | Risk + Scenario 节点 | 风险识别是 YCA 合规判断的重要组成 |
| P3 | 指南 | 30 | 精选 knowledge_blocks | 数量少但质量高 |
| P4 | 其余文章（政策解读/新闻） | ~47,000 | 可选的推论补充 | 体量大但边际价值递减，视情况分批

## 五、实现文件清单

| 文件 | 作用 | 对应步骤 |
|------|------|:--:|
| `tools/prep_v10_material_pool.py` | 从 V10 过滤有效法规 + 筛选文章/案例 → 生成原料池 JSON | 第〇步 |
| `tools/migrate_v10_nodes.py` | 读 V10 kg_nodes → 字段映射 → 写 OOE kg_nodes | 第一步 |
| `tools/migrate_v10_enrich.py` | LLM 补全 element_type + 重建 derives_from/sourced_from 边 | 第二步 |
| `tools/migrate_v10_verify.py` | 验证迁移结果（引用完整性、去重、C1-C7 复查） | 第二步后 |
| `tools/consume_material_pool.py` | 分批消费原料池 → OOE 管线（法规/文章/案例分离路由） | 第三步 |

### 原料池 JSON 结构设计

```json
{
  "pool_version": "v10-extract-2026-07-22",
  "effective_regulations": [
    {"material_id": "RM_xxx", "title": "...", "body_text": "...", "decay_status": null},
  ],
  "selected_articles": [
    {"material_id": "RM_xxx", "title": "...", "body_text": "...", "action_indicators": ["申报", "填报"]}
  ],
  "cases": [...],
  "guides": [...],
  "stats": {
    "total_regulations": 85956,
    "excluded_repealed": 29668,
    "excluded_expired": 1260,
    "effective_regulations": 55028,
    "selected_articles": 15000,
    "cases": 4117,
    "guides": 30
  }
}
```

### 回滚方案

- 所有迁移节点标记 `source_batch_id = 'v10-migration'`
- 原料池文件独立存储（`data/material_pools/`），不污染 oo.db
- 回滚时删除该 batch_id 的所有节点 + 边
- 迁移前自动备份 oo.db

## 六、风险与注意事项

| 风险 | 影响 | 缓解 |
|------|------|------|
| element_type 补全不准 | 分类错误传播到推理链 | 人工抽检 5%，不准确率 > 10% 则调整 prompt 重跑 |
| authority_level 推断错误 | 冲突仲裁（R5）优先级错乱 | 仅从 legal_ref 关键词推断，不确定的标 L3 |
| 迁移后边稀疏 | BFS 推理链覆盖率低 | 第二步专门重建边，不依赖 V10 原有边 |
| 迁移数据与管线产出冲突 | 同义节点两套 ID | 第三步语义去重合并 |
| 废止法规未过滤干净 | 无效法规进入本体 | 第〇步做 title/body 全文匹配 regulation_number，宁可多排除不可漏入 |
| 文章→Action 提取质量差 | Actions 产出不可用 | 先小批试跑 50 篇，人工评估 Action 可用性 ≥ 80% 再批量 |
| LLM 成本 | 大规模管线消费 | Kimi batch 模式（半价），先做成本估算；第三步管线按优先级分批，不一次全跑 |
| oo.db 膨胀 | 从 1.12MB → 可能 30-50MB | 可接受（V10 eval.db 3.3GB） |

## 七、验证清单

### 试点阶段
- [ ] 200 nodes 全部成功写入 oo.db，字段无缺失
- [ ] node_id 映射表完整（200 条映射）
- [ ] element_type 补全准确率 ≥ 90%（人工抽检 20 条）
- [ ] C1-C7 复查：axiom 通过率记录（目标 ≥ 80%）
- [ ] StagingGate V1-V4 全部通过
- [ ] 20 条法规管线正常产出 candidates → nodes
- [ ] 20 条文章产出 Actions（人工评估可用性 ≥ 80%）
- [ ] 5 条案例产出 risk/scenario 节点
- [ ] 迁移节点与管线产出无冲突（语义去重通过）
- [ ] 现有 436 节点未被损坏
- [ ] LLM 成本和时间已记录，全量估算可信

### 全量阶段
- [ ] 迁移后 kg_nodes 行数 = V10 有效行数 - 过滤数
- [ ] node_id 映射表完整（每个 V10 node_id 有对应 OOE id）
- [ ] element_type 填充率 100%
- [ ] authority_level 无 NULL
- [ ] source_batch_id = 'v10-migration' 一致
- [ ] 无重复 label+domain_id 组合
- [ ] StagingGate V1-V4 通过
- [ ] 回滚验证：删除 v10-migration batch 后恢复原状
