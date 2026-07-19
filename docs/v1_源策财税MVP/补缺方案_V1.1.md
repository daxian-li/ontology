# OOE 本体结构说明 + 补缺方案

> **Part A**：本体结构说明（来自 `docs/本体结构说明.md`，根基文件）
> **Part B**：补缺实施方案（6 Phase，基于真实原料）

---

# Part A — OOE 本体结构说明

> 本文档是本体工程的根基文件。内容以两份上游文档为权威来源：
> - [整体方案_ontology_V3.0.md](../../docs/整体方案_ontology_V3.0.md) — YCA 产品定义、120 场景→MVP 收敛、五维模型、13 条宪法规则
> - [AI 原生知识体系方案（总分版）](../../tax-coach-eval/docs/v9_AI原生知识体系/01_AI原生知识体系方案（总分版）.md) — 两类 Agent 架构、知识底座定位、业务身份×可信度层级、四行三列铁律
>
> 本文档不发明新概念，只做三件事：**1) 说明 YCA 定位和价值 2) 解释本体为什么长这样 3) 展示当前实现状态**。

---

## 一、YCA 定位：中小企业主的税务决策Agent

> 来源：整体方案 V3.0 §1 产品定义

### 1.1 一句话

> 来源：整体方案 V3.0 §1.1 原文

**源策（YCA）是面向中小企业的本体驱动的企业决策Agent，对外呈现为财税决策顾问。**

两个称谓的关系：
- **企业决策Agent** — 长期定位。YCA 不限于税，是按"企业做什么决策"组织的。财税是第一个垂直领域，后续扩展至法务/用工/合同/融资等企业决策域。
- **财税决策顾问** — 当前 MVP 的表达。像一个精通全税种的老会计，随时告诉老板"能还是不能""为什么""有什么风险"。

两者不矛盾：**企业决策是屋顶，财税是第一个房间。**

### 1.2 目标用户

| 画像 | 核心痛点 | 使用频率 |
|------|---------|---------|
| **代账公司会计**（一人负责 30-80 家客户） | 客户问题千奇百怪、法规变化快记不住、出错赔钱 | 日活，每天 10-20 次判断 |
| **中小企业老板/财务**（50-500 人） | 遇到问题只能百度，结果互相矛盾不敢信 | 周活，不确定时才问 |
| **财税事务所顾问** | 初级不敢下结论，高级时间稀缺 | 日活，每个项目都用 |

### 1.3 四条设计原则

| 原则 | 内涵 |
|------|------|
| **结论前置** | 第一句就是 YES/NO，不说"根据相关规定……"绕圈子 |
| **依据可见** | 每个结论旁附法规原文链接，点开就能验证 |
| **风险分级** | 红/黄/绿风险标签，老板一眼看懂 |
| **敢于不答** | 超出本体覆盖范围时列出缺失信息，不瞎编 |

### 1.4 MVP 覆盖的 6 个场景

从 120 个候选场景经 Kano + 错误容忍度两层筛选，收敛到 6 个场景。

#### 功能价值分类

按「用户拿这个功能做什么」，6 个场景分属 4 种功能价值：

| 功能价值 | 含义 | 对应场景 | 用户感知 |
|---------|------|---------|---------|
| **合规判断** | 给一个操作/一笔费用，判断合规不合规 | A.进项抵扣 B.费用扣除 D.发票合规 | "能还是不能" |
| **精准算税** | 给定参数，算出该缴多少税 | C.薪酬个税与社保 | "该缴多少" |
| **主动筹划** | 不用你问，主动发现省钱机会 | E.税收优惠发现 | "你能省X万" |
| **行动指引** | 不仅判断，还告诉你怎么操作 | F.留抵退税判断 | "AI帮你要钱" |

#### 对应 v9 的四个知识 Agent

> 来源：v9 知识体系方案 §1.2，四个知识 Agent = 查询 Agent / 咨询 Agent / 检验 Agent / 底稿 Agent

| 知识 Agent | 能力 | MVP 覆盖 | 对应场景 |
|------------|------|:--------:|---------|
| **查询 Agent** | 精确检索法规原文、定义、参数 | ✅ | A B C D F 的基础检索 |
| **咨询 Agent** | 跨知识簇推理，给出方案和建议 | ✅ | E（优惠发现需跨税种关联） |
| **检验 Agent** | 逐条交叉验证合规性 | ✅ | A B C D（合规判断的核心引擎） |
| **底稿 Agent** | 生成操作模板、计算底稿 | ⚠️ 部分 | F（退税申请材料清单）其余 V0.2+ |

**当前 MVP 主力是 检验 Agent + 查询 Agent，咨询 Agent 初步覆盖（E 场景），底稿 Agent 最弱。**

#### 6 个场景详情

| 场景 | 功能价值 | 知识Agent | Kano类型 | 为什么进 MVP |
|------|---------|----------|---------|-------------|
| A. 进项税抵扣判断 | 合规判断 | 检验+查询 | 基本型·零容忍 | 日频最高，规则最明确，技术风险最低 |
| B. 费用税前扣除限额 | 合规判断 | 检验+查询 | 基本型·零容忍 | 招待费/广告费/佣金/福利费四大限额 |
| C. 薪酬个税与社保 | 精准算税 | 检验+查询 | 基本型·零容忍 | 每月必经，错了直接赔钱 |
| D. 发票合规管理 | 合规判断 | 检验+查询 | 基本型·零容忍 | 领用/开具/认证/红冲/作废全生命周期 |
| E. 税收优惠发现 | 主动筹划 | 咨询+查询 | 期望型·零容忍 | 42% SMB 漏享优惠，"你能省X万"——付费意愿最强 |
| F. 留抵退税判断 | 行动指引 | 检验+底稿 | 期望型·零容忍 | 主动发现可退税额，"AI 帮你要钱"感知极强 |

### 1.5 YCA 三层价值

从「通用 Chatbot 能回答什么」到「YCA 能给什么」的关键跨越：

```
通用 Chatbot: "业务招待费的扣除限额是发生额的 60% 且不超过收入的 5‰"
                    ↑
              回答了"法规是什么"，但没有回答"你该怎么办"

YCA L1（知己）: "你是一般纳税人，本季度招待费实际 30 万，扣除限额 4 万，超出 26 万"
YCA L2（知法）: "超出部分需纳税调增 26 万，风险等级黄色，依据企业所得税法实施条例第 43 条"
YCA L3（知行）: "请在次年 5 月 31 日前填报 A105000 表第 15 行进行调增，需准备：招待费明细账、发票复印件、业务招待审批单"
                    ↑
              回答了"你的情况"+"该怎么办"+"什么时候"+"准备什么"
```

**YCA 与通用 Chatbot 的本质区别**：Chatbot 回答的是「世界知识」，YCA 回答的是「你的决策」。

### 1.6 YCA 在两类 Agent 架构中的位置

> 来源：AI 原生知识体系方案（总分版）§1.2

YCA 是 **知识Agent**（Knowledge Agent）——知识底座能力的直接前端表达。不是绑定特定 SaaS 工作流的工具Agent。

作为知识Agent，YCA 使用知识底座的方式：
- **理解**：知识帮 YCA 理解用户问题属于什么域、涉及什么法规、有什么前置条件
- **规划**：知识告诉 YCA 正确的步骤和决策树
- **执行**：知识提供公式/规则/门槛
- **验证**：知识帮 YCA 自检结果是否合规、是否自洽、是否有遗漏

**关键原则**：**Agent 不拥有规则**——规则统一由本体管理。Agent 只负责：理解用户意图 → 调用引擎推理 → 呈现结果。

---

## 二、从价值倒推：本体需要长什么样

### 2.1 核心洞察

**本体不是"把财税知识存起来"，而是"把决策链存起来"。**

一条完整的决策链：
```
我的企业画像 → 适用于哪些法规 → 当前操作是否合规 → 
不合规会有什么风险 → 需要采取什么行动 → 行动依据哪条法律
```

本体必须能表达这个链条的每一环。缺失任何一环，决策就不完整。

### 2.2 五个维度各支撑什么价值

| YCA 给用户的价值 | 需要什么能力 | OOE 维度 |
|-----------------|-------------|---------|
| 知道"我是谁" | 企业画像：身份、行业、规模 | **ABox** (enterprise) |
| 知道"什么规定管我" | 法规原文 + 推导规则 + 参数值 | **ABox** (axiom/theorem/param) |
| 保证"定义一致，逻辑自洽" | 实体类型定义 + 值域约束 + Schema 校验 | **TBox** (YAML) |
| 判断"我合规吗" | IF-THEN 判断 + 确定性计算 | **Rules** (kg_rules) |
| 知道"不合规会怎样" | 风险点 + 后果 + 等级 | **ABox** (risk nodes) |
| 知道"谁和谁关联" | 推理链（BFS 图遍历） | **Graph** (kg_edges) |
| 知道"怎么办" | 操作步骤 + 时限 + 材料 + 权限 | **Actions** (actions) |
| 追溯"凭什么这么说" | 结论→定理→公理→法规原文 | **Graph** (derives_from/sourced_from) |

### 2.3 为什么是 OOE 五维（不是本体论分层）

> 来源：整体方案 V3.0 §4.1.1 OOE vs Palantir vs 传统本体

**关键区分**：OOE 五维不是本体论（Ontology Theory）分层，是决策引擎产品分层。传统语义网只有 TBox + ABox 两层（±RBox），OOE 在此基础上扩展了 Rules/Graph/Actions 三个工程维度，对应决策链上"概念→事实→判断→推理→行动"五个环节。

与学术界的分层对比：

| 维度 | OOE 定位 | 传统本体论有没有 | 为什么 OOE 需要独立 |
|------|---------|:------------:|-------------------|
| TBox | 概念框架（YAML Schema） | ✅ TBox | SMB 没有领域专家驻场，Schema 必须显式、可读 |
| ABox | 事实数据（DB 表） | ✅ ABox | 企业实例与行业知识双层物理分离 |
| Rules | 业务判断规则（kg_rules） | ❌ 归入 TBox 公理 | 财税规则有法律位阶，上位法优于下位法，需独立可信度体系 |
| Graph | 图计算层（BFS 推理链） | ❌ 图即存储 | OOE 分离存储和计算——SQLite 存储，BFS 计算，换引擎不影响算法 |
| Actions | 运行时执行层 | ❌ 不考虑 | SMB 没有 ERP，Action = 填哪张表、什么时限，是决策链最后一环 |

> **命名原则**：本文档称"OOE 五维"，不称"本体五维"。后者暗示这是本体论的分层标准，前者表达这是 OOE 引擎的五个工程维度。

**一句话**：Palantir 的本体是 **operational data fabric**。OOE 是 **decision-to-action knowledge engine**。同一个词（本体），不同的战场。

---

## 三、OOE 五维模型

**五维的层级归属一览**：

| 维度 | 性质 | 说明 |
|------|------|------|
| TBox | 知识层 — 概念框架 | 定义"世界应该有什么类型"（YAML Schema） |
| ABox | 知识层 — 事实数据 | 存储"世界实际有什么"（DB 表） |
| Rules | 执行层 — 业务判断 | IF-THEN 规则引擎，三层可信度（kg_rules） |
| Graph | 计算层 — 图推理 | BFS 推理链，存储与计算分离（SQLite 存，BFS 算） |
| Actions | 执行层 — 行动输出 | 本体驱动的运行时，决策链最后一环（actions 表） |

> **命名**：称"OOE 五维"，不称"本体五维"。前者是 OOE 引擎的五个工程维度，后者暗示是本体论的分层标准。传统语义网只有 TBox + ABox 两层，OOE 在此基础上为决策链扩展了 Rules/Graph/Actions 三个工程维度。

### 3.0 宪法规则（R1-R13）— 治理层

> 来源：整体方案 V3.0 §4.0。13 条宪法规则是 OOE 引擎的治理条款，约束 AI 行为和知识准入流程。**不属于 kg_rules 业务规则表**，不在推理链中执行，而是作为设计约束和审查标准。

| # | 规则 | 核心要义 |
|---|------|---------|
| R1 | 知识驱动优先 | 从领域原理出发定义类型，不从现有数据结构归纳 |
| R2 | 公理仅来自法律 | Axiom 的唯一来源是法律/行政法规/部门规章原文 |
| R3 | 定理仅来自推导 | Theorem 来自公理的精确推导，不是经验归纳 |
| R4 | 企业制度是推论 | 企业级制度属于 Corollary，层级低于公理/定理 |
| R5 | 冲突向上仲裁 | 推论<定理<公理，新法优于旧法，特别法优于一般法 |
| R6 | 数据止步于推论 | 数据归纳出的模式永远不自动晋升为公理/定理 |
| R7 | 来源决定层级 | 可信度由来源决定，不由内容决定 |
| R8 | 推论不入 KG 节点 | kg_nodes 只存公理和定理，推论不建独立节点 |
| R9 | 推论禁止独立逻辑 | 推论层只存差异化参数，不存独立的计算公式/判断规则 |
| R10 | 知识准入五道闸门 | G1 来源→G2 结构→G3 新颖→G4 一致性→G5 质量 |
| R11 | 定理变更涟漪效应 | 定理变更→扫描推论→逐条重验证→通知消费方 |
| R12 | 知识状态机 | Active→Watch→Deprecated，废止知识保留供溯源 |
| R13 | 变更影响阻断 | Golden Set 自动回归，下降>3% 阻断上线 |

> **宪法规则 vs 业务规则**：R1-R13 约束的是"OOE 引擎怎么运转"（治理层），kg_rules 约束的是"业务怎么判断"（执行层）。两者不混在同一张表、不跑在同一个推理引擎里。

### 3.1 TBox — 概念框架

**定义**："世界应该有什么类型"。

#### 分类逻辑

eval.db（tax-coach-eval 的 5,227 个节点）的实际数据告诉我们：**node_type 只有 axiom 和 theorem 两种**——它是知识的可信度标签，不是业务分类。业务分类走 **element_type**——一个独立的维度，表示"这条知识属于税收征管的哪个要素"。

eval.db 中 17 种 element_type（按出现频次排列）：

| element_type | 数量 | 含义 |
|-------------|------|------|
| 税收优惠 | 206 | 减免/抵免/退税政策 |
| 纳税申报 | 197 | 申报流程/时限/表单 |
| 计税依据 | 163 | 税基的确认/调整规则 |
| 纳税义务人 | 144 | 谁是纳税主体 |
| 课税对象 | 138 | 什么行为/财产被征税 |
| 税款征收 | 116 | 缴纳方式/期限/分期 |
| 税务登记 | 106 | 设立/变更/注销登记 |
| 税率 | 77 | 比例/定额/累进税率 |
| 税务检查 | 59 | 稽查程序/权限/配合 |
| 账簿凭证发票管理 | 52 | **发票**的开具/认证/红冲/作废 |
| 纳税期限 | 29 | 各税种申报截止日 |
| 纳税地点 | 18 | 属地/汇总缴纳规定 |
| 违章处理 | 14 | 滞纳金/罚款/刑事责任 |
| 税收保全与强制执行 | 5 | 查封/冻结/拍卖 |
| 征税主体 | 5 | 税务机关权限划分 |
| 税务争议处理 | 4 | 行政复议/诉讼/听证 |
| 纳税环节 | 3 | 生产/批发/零售各环节 |

> **发票在哪**：element_type = "账簿凭证发票管理"，52 个节点。**合同没有独立 element_type**，相关内容分布在"课税对象""计税依据"等类型中。

**结论**：OOE 的 TBox 实体类型不需要 BusinessDocument。**node_type 管可信度（axiom/theorem），element_type 管业务分类**——两个正交维度。当前 ontology 项目的 building.py 已定义了 18 种 ELEMENT_TYPES + 11 种 EXTENSION_TYPES，与 eval.db 的 17 种高度一致。

#### 13 种实体类型（全表 + 实例）

| # | 类型 | 类别 | 含义 | 实例 |
|---|------|------|------|------|
| 1 | **Regulation** | 知识源 | 税收法律/行政法规/部门规章 | 《中华人民共和国企业所得税法实施条例》 |
| 2 | **TaxType** | 知识源 | 税种 | 增值税 / 企业所得税 / 个人所得税 |
| 3 | **Axiom** | 可信度标签 | 法规原文，一字不改 | "企业发生的与生产经营活动有关的业务招待费支出，按照发生额的60%扣除，但最高不得超过当年销售（营业）收入的5‰。" |
| 4 | **Theorem** | 可信度标签 | 从公理推导的可执行规则 | "业务招待费扣除限额 = min(实际发生额×60%, 营业收入×5‰)，超出部分需纳税调增" |
| 5 | **Enterprise** | 决策对象 | 纳税主体，决策的"主语" | 某科技有限公司 / 一般纳税人 / 信息技术服务业 / 年营收800万 |
| 6 | **Scenario** | 推理要素 | 触发问询的业务情境 | "企业注销-其他应付款处理" / "年终奖计税方式选择" |
| 7 | **Rule** | 推理要素 | IF-THEN 判断/计算逻辑 | "IF 费用类型=业务招待费 AND 实际发生额×60% > 营业收入×5‰ THEN 扣除限额=营业收入×5‰，超限部分需调增" |
| 8 | **Parameter** | 推理要素 | 阈值/税率/扣除率/限额值 | "业务招待费扣除率=60%""营业收入扣除上限=5‰" |
| 9 | **Risk** | 推理要素 | 不合规的后果 | "招待费超额未调增 → 风险等级黄色 → 后果：补税+滞纳金+罚款" |
| 10 | **Action** | 执行输出 | 可执行的步骤清单 | "填报A105000表第15行调增 / 时限：次年5月31日 / 材料：招待费明细账、发票复印件、审批单" |
| 11 | **Tenant** | 基础设施 | 多租户隔离边界 | "某代账公司" — 一个Tenant下有多个User和多个Enterprise |
| 12 | **User** | 基础设施 | 租户下的操作者 | "张三 / 主办会计 / 归属某代账公司" |
| 13 | — | — | **element_type 不是实体类型，是知识节点的业务分类维度**（见上表 17 种） | — |

> **可信度层级 + 业务分类 = 两个正交维度**。一条 kg_node 同时有 node_type（axiom/theorem，管理"多权威"）和 element_type（管理"关于什么"）。例如 43号文原文 → node_type=axiom, element_type=计税依据。

13 种关系类型（来源：V3.0 §4.5）：

**核心边 8 种（入图，参与 BFS 推理链）**：

| 边类型 | 方向 | 含义 | 实例 |
|--------|------|------|------|
| derives_from | theorem → axiom | 定理从公理推导（推理链主干边，第 1 号位） | "招待费扣除限额定理" derives_from "实施条例第43条(axiom)" |
| sourced_from | theorem/rule → regulation | 规则来源于法规 | "招待费限额判断规则" sourced_from "企业所得税法实施条例" |
| constrains | axiom → theorem | 上位规则约束下位规则 | "实施条例第43条(axiom)" constrains "招待费60%扣除(定理)" |
| depends_on | theorem → theorem | 定理的前提依赖 | "招待费调增定理" depends_on "招待费扣除限额定理"（先算限额才能判断是否调增） |
| applies_to | theorem/rule → enterprise/scenario | 适用范围 | "小规模纳税人3%征收率(定理)" applies_to "小规模纳税人企业" |
| is_a | entity → entity | 子类层级关系 | "增值税专用发票" is_a "发票" |
| relates_to | 双向 | 一般性关联 | "进项抵扣资格(定理)" relates_to "发票认证时限(定理)" |
| contradicts | 双向 | 矛盾（需仲裁） | "A文号规定3%征收率" contradicts "B文号规定5%征收率" → 触发冲突向上仲裁(R5) |
| supersedes | 新 → 旧 | 替代关系 | "2024年新个税法实施条例" supersedes "2018年旧条例" |

**应用层边 4 种（不入图，不参与 BFS）**：

| 边类型 | 方向 | 含义 | 实例 |
|--------|------|------|------|
| triggers | rule/scenario → action | 规则触发动作 | "招待费限额判断(rule)" triggers "纳税调增申报(action)" |
| affects | action → enterprise/parameter | 动作影响 ABox 实例 | "纳税调增申报(action)" affects "应纳税所得额(parameter)+260,000" |
| requires | action → action/parameter | 动作前置依赖 | "退税申请(action)" requires "进项转出申报已完成(action)" |
| has_evidence | 任意 → raw_material | 证据链追溯 | "招待费扣除限额(定理)" has_evidence "实施条例第43条原文(raw_material#42)" |

### 3.2 ABox — 事实数据

**定义**："世界实际有什么"。

**核心知识节点（kg_nodes）**：存储 axiom、theorem、regulation、tax_type、scenario、risk 六种实体类型的实例。

**企业实例（enterprises）**：纳税主体画像。

**三层知识组织（域→簇→块）**：

| 层级 | 表 | 说明 | 当前规模 |
|------|-----|------|---------|
| 域（Domain） | domain_id | 按税种/业务领域分类（B1增值税/B2企业所得税/...） | 5 个活跃域 |
| 簇（Cluster） | cluster_id | 域内的知识点聚类（如 B2_C06=税前扣除限额） | 7 个簇 |
| 块（Block） | knowledge_blocks | 具体知识单元（定义/规则/计算/案例/步骤） | 40 块 |

**采集管线**（raw_materials → candidates → staging_facts → kg_nodes）：
- 知识不是手工编写的，而是从法规文件、政策文章中持续提取的
- 每条知识可追溯至来源文档（血缘追溯 S4）

### 3.3 Rules — 业务规则层

**定义**："具体业务怎么判断"。

> Rules 在 OOE 中有两层，不混在一起：
> - **宪法规则（R1-R13）**：治理层，约束引擎行为。见 §3.0。
> - **业务规则（kg_rules）**：执行层，IF-THEN 判断逻辑。本节讨论的即是这一层。

**三层可信度**（来源：V3.0 §4.3）：

| 层级 | 含义 | 来源 | 存储位置 |
|------|------|------|---------|
| **公理（Axiom）** | 法规原文，一字不改，绝对权威 | 法律/行政法规 | kg_nodes |
| **定理（Theorem）** | 从公理推导的公式+参数+约束 | 公理的精确推导 | kg_nodes + knowledge_blocks |
| **推论（Corollary）** | 场景化解释和补丁规则 | LLM/管线提取，未经 BFS 验证 | knowledge_blocks + derived_params |

**四行三列铁律**（来源：v9 知识体系方案 §3.6.1）：

| | axiom | theorem | corollary |
|---|:---:|:---:|:---:|
| kg_nodes | ✅ | ✅ | ❌ |
| knowledge_blocks | ✅ | ✅ | ✅ |
| derived_params | ❌ | ❌ | ✅ |
| kg_rules | ❌ | ✅ | ✅ |

**业务规则类型**（kg_rules.rule_type）：

| 类型 | 含义 | 示例 |
|------|------|------|
| condition | 条件判断 | "进项抵扣资格判断" |
| limit | 限额规则 | "招待费限额判断" |
| calculation | 计算公式 | "增值税应纳税额计算" |
| time_limit | 时效规则 | "专票认证时限" |

#### derived_params（推论参数库）

即「从推理中导出的具体参数值」——中文可以理解为**推论参数库**。按照四行三列铁律，推论（Corollary）不能建 kg_node，只存在 knowledge_blocks + derived_params + kg_rules 三张表里。derived_params 存的是"按定理公式算出来的、具体到某个场景/某个企业的数字"。

ooe.db 中的表结构：

| 字段 | 含义 | 实例 |
|------|------|------|
| name | 参数名 | "业务招待费扣除率" |
| value | 数值 | 0.6 |
| unit | 单位 | "比例" / "元" / "%" |
| expression | 计算公式 | "min(实际发生额×60%, 营业收入×5‰)" |
| block_id | 出自哪个知识块 | → knowledge_blocks.id |
| rule_id | 关联哪条规则 | → kg_rules.id |

> eval.db 中 derived_params 有 1,201 条。param_type 分布：condition(803) + time(208) + rate(70) + recommendation(8) + threshold(7) + scenario(5)。实际例子："2%征收率 = 2%""总机构应预缴税额 = 50%""销售额监控阈值 = 500万元"。

### 3.4 Graph — 图计算层

**定义**："知识怎么连起来"。

**关键区分**：OOE 的 Graph 不是图存储层，是 **图计算层**。存储用 SQLite 邻接表（kg_nodes/kg_edges），计算用 BFS 推理链遍历。与传统语义网"图即存储"不同——分离后换存储引擎不影响图算法。

节点 = 公理 + 定理（推论不建 KG 节点）。边 = 8 种核心关系 + 4 种应用层关系。

推理链示例（招待费扣除）：
```
enterprise ──applies_to──▶ theorem(招待费扣除限额)
theorem    ──derives_from──▶ axiom(实施条例第43条)
axiom      ──constrains────▶ rule(招待费限额判断)
rule       ──triggers──────▶ action(纳税调增)
action     ──affects───────▶ enterprise(应纳税所得额+260,000)
```

### 3.5 Actions — 运行时执行层（本体之上）

**定义**："判断完做什么"。

> 来源：整体方案 V3.0 §4.7

**关键区分**：Action 不属于本体知识层，是 **本体驱动的运行时执行层**。传统 DL/W3C 本体只描述世界、不定义行动。OOE 把 Action 列为第五维是因为 SMB 的决策链最后一环是"知道怎么办"——填哪张表、什么时限、补多少钱。

**Action 不是装饰，是五维中的一等公民**。没有 Action，"决策卡片"就是一段文字——判断完了用户自己去想怎么办。

**6 种 Action 类型**（来源：V3.0 §4.7 表）：

**分类逻辑**：按「判断结论落地到哪个执行通道」分类，不是按税法条文分类。一个会计拿到"招待费需调增 26 万"这个结论后，手上要做的事落在 5 个通道：

```
判断结论：招待费超额 26 万，需纳税调增
    │
    ├─ 金税系统通道 → 申报调整（填A105000表）+ 补缴/退税（缴款）
    ├─ 文档系统通道 → 备案/留档（存证备查）
    ├─ 通讯工具通道 → 通知/提醒（告知老板）
    ├─ 财务软件通道 → 调账处理（修改分录）
    └─ 业务系统通道 → 合规整改（修改操作流程）
```

6 种类型 = 5 个执行通道 × 不同的操作性质：

| # | Action 类型 | 执行通道 | 操作性质 | 实例 |
|---|-----------|---------|---------|------|
| 1 | **申报调整** | 金税系统 | 修改已申报/待申报数据 | 填报A105000表第15行调增招待费 / 进项转出申报 |
| 2 | **补缴/退税** | 金税系统 | 触发资金流入/流出 | 补缴差额税款+滞纳金 / 申请留抵退税 |
| 3 | **备案/留档** | 文档系统 | 生成/保存文件 | 招待费明细账+发票复印件+审批单留存备查 |
| 4 | **通知/提醒** | 通讯工具 | 触达相关人员 | 通知老板补税金额 / 提醒会计60日内复查 |
| 5 | **调账处理** | 财务软件 | 修改会计分录 | 借：管理费用 贷：应交税费-进项转出 |
| 6 | **合规整改** | 业务系统 | 修改业务操作流程 | 调整社保基数 / 更正发票抬头 / 补签劳动合同 |

> **为什么是 6 种不是 5 种也不是 7 种**：申报调整和补缴/退税虽然都走金税系统通道，但性质不同——前者是改数据（更正申报），后者是动资金（实际缴款/收款）。分开后 Action 的 authority 和 deadline 可以独立设置（申报调整可由会计确认，退税需老板审批）。

**Action 的结构**（9 字段，来源：V3.0 §4.7）：

```
Action {
  type:           申报调整 | 补缴退税 | 备案留档 | 通知提醒 | 调账处理 | 合规整改
  trigger:        触发条件（来自哪个 Rule 的输出）
  preconditions:  前置条件列表
  steps:          操作步骤（有序列表，每步标注自动/人工）
  effects:        执行后的影响
  deadline:       时限
  authority:      权限（自动执行/需某角色审批）
  evidence:       留痕要求
  basis:          法规依据（追溯到哪个公理节点）
}
```

**Action 与 Rules/Graph 的关系**：

```
Rule: "招待费超过扣除限额 → 需纳税调增"
   │
   ├── Action 1: 申报调整
   │     trigger: 调增金额 > 0
   │     steps: [填写A105000表调增栏, 重新计算应纳税额]
   │     effects: [应纳税所得额 += 调增金额]
   │     deadline: 汇算清缴截止前
   │     authority: 主办会计确认后执行
   │
   └── Action 2: 通知/提醒
         trigger: 调增金额 > 0
         steps: [生成补缴通知, 附计算过程+法规依据]
         deadline: Rule 输出后及时通知
         authority: 自动生成，会计确认后发送
```

**当前 MVP 覆盖的行动规模**（来源：V3.0 §4.7）：

| 场景 | 典型 Action |
|------|-----------|
| A. 进项税抵扣 | 进项转出申报 + 通知客户补缴 |
| B. 费用扣除 | 纳税调增申报 + 调账分录 + 留存备查 |
| C. 薪酬个税社保 | 社保基数调整 + 补缴滞纳金 |
| D. 发票合规 | 异常凭证进项转出 + 60日复查提醒 |
| E. 税收优惠发现 | 优惠备案 + 申报表修改 |
| F. 留抵退税 | 退税申请 + 资料准备清单 |

**关于 action_type 的覆盖范围**：

当前 6 种类型覆盖了 6 个 MVP 场景中所有需要的操作类型。但按税收征管法的完整框架审视，以下操作类型暂未覆盖：税务登记（设立/变更/注销）、发票管理全生命周期（领用/开具/认证/红冲）、税收优惠管理（审批/备案/抵免）、税务检查应对（稽查配合/申诉/约谈）、凭证档案管理。

这些类型的缺失是因为 MVP 场景尚未覆盖对应的业务场景。随着 V0.2（合同风险扫描、年终奖优化、经营主体对比、高新认定）和 V0.3（股权激励、研发加计扣除、跨境代扣代缴）场景的扩展，action_type 将相应扩展。**扩展原则**：不是先在代码里把 action_type 枚举写全，而是在场景驱动下，需要什么类型的操作就添加什么类型。

---

## 四、当前实现状态

| 维度 | 表/文件 | 应有 | 实有 | 状态 |
|------|--------|------|------|:--:|
| **TBox** | YAML Schema + kg_nodes | 6 种 node_type 有实例 | 2 种（axiom+theorem） | ⚠️ 缺 4 种 |
| **ABox** | kg_nodes | 全部 6 种 node_type 有数据 | 32 行（仅 axiom+theorem） | ⚠️ |
| **ABox** | raw_materials | >0 | 0 行 | ❌ 管线断裂 |
| **ABox** | candidates | >0 | 0 行 | ❌ 管线断裂 |
| **ABox** | staging_facts | >0 | 0 行 | ❌ 管线断裂 |
| **ABox** | knowledge_blocks | credibility 列 | 40 行（缺列） | ⚠️ |
| **Rules** | kg_rules | — | 21 行 | ✅ 能跑 |
| **Rules** | kg_rule_conflicts | >0 | 0 行 | ⚠️ |
| **Graph** | kg_edges | 13 种全有数据 | 5 种（35 行） | ⚠️ 缺 8 种 |
| **Actions** | actions | >0 | **0 行** | ❌ 完全空壳 |

**一句话总结**：YCA 现在能回答"合规吗"，不能回答"怎么办"。Actions 0→1 是整个本体最有杠杆效应的补缺。

---

## 五、一个完整决策链走通五维

**场景**：某科技公司老板问「这季度招待客户花了 30 万，能全扣吗？」

```
1. [ABox: enterprise] 企业画像
   → 一般纳税人 | 信息技术服务业 | 年营收 800 万

2. [ABox: theorem + Graph: derives_from] 知识检索
   → 定理"业务招待费扣除限额" derives_from 公理"实施条例第 43 条"

3. [Rules: kg_rules] 规则匹配
   → IF expense=招待费 AND actual=300,000
   → THEN 扣除限额 = min(300,000×60%, 8,000,000×5‰) = 40,000
   → 超出 260,000 → 需纳税调增

4. [ABox: risk node] 风险评估
   → 风险"招待费超额未调增" | 等级: 黄色 | 后果: 补税+滞纳金

5. [Actions: actions] 给出操作 ← 当前缺失
   → Action 1 (申报调整): 填报 A105000 表第 15 行 | 时限: 5月31日
   → Action 2 (备案/留档): 招待费明细账、发票、审批单留存备查
   → Action 3 (通知/提醒): 通知老板补税金额

6. [Graph] 决策路径追溯
   → enterprise → theorem → axiom → rule → action
```

**这个链条中，第 5 步（Actions）是离用户最近的一环**。前 4 步得出"需调增 26 万"，但如果到此为止，老板还是不知道怎么办。第 5 步告诉他具体操作——填哪张表、什么时候、准备什么——才是他真正需要的。

当前这个链条在第 5 步断裂。

---

## 六、原料来源

> Actions 从真实业务场景中来，不凭空捏造。

| 来源 | 位置 | 内容 | 与 Action 的关系 |
|------|------|------|-----------------|
| 实操指南文章 | tax-coach-eval/文章库/ | 215 篇实操指南 | 天然包含操作步骤、时限、材料清单 |
| 已提取规则 | eval.db → kg_rules (2,222 条) | 部分 then_conclusion 含操作指令 | 规则的 then 端天然对应 Action |
| 已提取知识 | eval.db → kg_nodes (5,227 个) | axiom + theorem | Action 的法律依据 |
| 原始文档 | eval.db → raw_materials (152,807 条) | 法规原文 | 证据追溯链的起点 |
| 现有种子 | ontology/data/seed_data.py | 21 条规则 + 26 参数 | Rule→Action 的触发关系 |

---

# Part B — 补缺实施方案

> **核心原则**：Actions 从原料中来，不凭空捏造。
> **原料来源**：tax-coach-eval 项目 — 152K raw_materials + 215 篇实操指南 + eval.db 中 2,222 条规则

---

## 原料发现概要

| 原料源 | 位置 | 数量 | 与 Action 的关系 |
|--------|------|------|-----------------|
| 实操指南文章 | `tax-coach-eval/文章库/` | 215 篇 txt | 每篇含明确的操作步骤、前置条件、时限 |
| 已提取规则 | `eval.db → kg_rules` | 2,222 条 | 部分 then_conclusion 已含操作指令（如"试点纳税人开票→步骤"） |
| 原始文档 | `eval.db → raw_materials` | 152,807 条 | 法规原文，可追溯 evidence |
| 政策文章 | `eval.db → policy_articles` | 11,492 篇 | 政策解读，可提取合规动作 |
| 已提取节点 | `eval.db → kg_nodes` | 5,227 个 | axiom/theorem，action 的法律依据 |
| 已提取边 | `eval.db → kg_edges` | 3,580 条 | 可建立 action ↔ rule ↔ node 关联 |

**关键发现**：eval.db 中没有任何 `actions` 表，文章库中的实操内容从未被结构化为 Action。这是之前提取工作的盲区。

---

## 执行顺序

```
Phase 0 (原料勘探) — 从文章库和 eval.db 中精选 15 篇最典型的实操文章
  ↓
Phase 1 (Schema 修复) — knowledge_blocks 缺 credibility 列
  ↓
Phase 2 (TBox 补充) — regulation/tax_type/scenario/risk 节点
  ↓
Phase 3 (Graph 补充) — 剩余 8 种边类型
  ↓
Phase 4 (Actions 提取+落地) — 从精选文章中提取结构化 Action → seed + API + Service
  ↓
Phase 5 (ABox 管线端到端) — 用一篇真实文章走通完整管线
  ↓
Phase 6 (前端 Actions 页面)
```

---

## Phase 0: 原料勘探与精选

**目的**：确定 15 篇最有 Action 提取价值的文章，覆盖全部 6 种 action_type。

**操作**：
1. 扫描 215 篇文章，找含"步骤/操作/办理/申报/缴纳/流程"关键词的文章
2. 按 action_type 分类精选：
   - `declaration_adjustment` → 企业注销/汇算清缴类文章
   - `tax_payment` → 税款计算/缴纳类文章
   - `filing` → 申报/备案类文章
   - `notification` → 时限提醒/通知类
   - `account_adjustment` → 进项转出/账务调整类
   - `compliance_fix` → 补缴/补救/稽查应对类
3. 每篇标注：文件名、对应 action_type、关联的已有 rule/axiom

**产出**：`data/action_sources.json` — 15 篇文章的元数据表（文件名、action_type、关联规则、关键段落摘录）

---

## Phase 1: Schema 修复

**问题**：SQLite DB 缺少 `knowledge_blocks.credibility` 列。

**新建**：`app/db_migrations.py` — `run_migrations(engine)` 启动时自动添加缺失列
**修改**：`app/main.py` — lifespan 中调用 run_migrations（+2 行）

---

## Phase 2: TBox 补充

**问题**：node_type 中仅 axiom/theorem 有数据（32行），regulation/tax_type/scenario/risk 四种类型零实例。node_type 管可信度，element_type 管业务分类——两个正交维度都要有种子数据。

**新建**：`data/seed_v11_data.py` — TBox 补充部分
- regulation(6): 《增值税法》《企业所得税法》《个税法》《征管法》《发票管理办法》《社保法》
- tax_type(5): 增值税/企业所得税/个人所得税/印花税/城建税
- scenario(6): 基于文章库真实场景（如"企业注销-其他应付款处理"、"年终奖计税方式选择"）
- risk(6): 基于文章库真实风险点（如"虚开专票风险"、"社保低报风险"）

> **发票和合同不在 entity type 层**。它们的领域分类走 element_type（已有"账簿凭证发票管理"），实例数据在 ABox 管线填充时入 enterprises 的关联表。Phase 5 的管线端到端测试会验证一个包含发票作为决策对象（element_type=账簿凭证发票管理）的完整场景。

**验证**：`python3 -c "SELECT node_type, COUNT(*) FROM kg_nodes GROUP BY node_type"` 预期 regulation/tax_type/scenario/risk 全部有数据

---

## Phase 3: Graph 补充

**新建**：`data/seed_v11_data.py` — 边补充部分
- sourced_from(6): axiom → regulation（法规来源追溯）
- is_a(2): 实体类型层级
- contradicts(2): 定理间矛盾
- supersedes(1): 新旧替代
- triggers/affects/requires: Phase 4 完成后补充（关联 Action）

---

## Phase 4: Actions — 从原料提取 + 落地

### 4.1 原料提取

从 Phase 0 精选的 15 篇文章中，手工提取结构化 Action。每条 Action 必须包含：

```
{
    "source_article": "文章库/《企业注销环节涉税安排的19个实操指南》/实操指南01.txt",
    "source_paragraph": "第88-196行",
    "action_type": "compliance_fix",
    "trigger_rule_name": "其他应付款-自然人股东-注销处理规则",
    "preconditions": [
        {"condition": "企业进入注销清算程序", "required": true},
        {"condition": "账上挂有自然人股东的其他应付款余额", "required": true}
    ],
    "steps": [
        {"step_number": 1, "description": "判断其他应付款的形成原因", "auto_or_manual": "manual"},
        {"step_number": 2, "description": "如有资金则直接归还股东（借：其他应付款-股东 贷：银行存款）", "auto_or_manual": "manual"},
        {"step_number": 3, "description": "如无资金但有其他应收款-股东，签债权债务抵消协议", "auto_or_manual": "manual"},
        {"step_number": 4, "description": "如无法归还且无法抵消，分批增资后归还（借：银行存款 贷：实收资本 → 借：其他应付款 贷：银行存款）", "auto_or_manual": "manual"}
    ],
    "effects": [
        {"entity_type": "Enterprise", "field": "taxable_income", "change": "避免转入营业外收入形成利润"}
    ],
    "deadline": "注销清算完成前",
    "authority": "accountant_confirm",
    "evidence_required": [
        {"document_type": "借款合同/借据", "description": "证明债权关系真实存在"},
        {"document_type": "打款银行流水", "description": "证明资金流向"},
        {"document_type": "债权债务抵消协议", "description": "如适用"},
        {"document_type": "股东会增资决议", "description": "如采用增资后归还方式"}
    ],
    "legal_basis": [
        "最高人民法院法释〔2003〕1号第十四条",
        "国家税务总局公告2014年第29号",
        "公司法关于非货币出资的规定"
    ]
}
```

**覆盖 6 种 action_type 的精选文章**：

| action_type | 来源文章 | 提取场景 |
|-------------|---------|---------|
| declaration_adjustment | 成熟期33指南-实操01 | 分红个税→工资薪金转化调整 |
| declaration_adjustment | 企业涉税风险360°-3.1 | 增值税风险指标异常→纳税调增 |
| tax_payment | 成长期48指南-实操03 | 自持物业出租→房产税缴纳方案 |
| tax_payment | 税务稽查全流程-4.1 | 稽查补税→税款缴纳时限 |
| filing | 成长期48指南-实操02 | 食堂买菜→发票替代方案→申报 |
| filing | 企业注销19指南-实操01 | 注销→其他应付款处理→汇算申报 |
| notification | 风险防御体系-1-3 | 精准监管预警→企业自查通知 |
| notification | 税务约谈技巧-1-2 | 被约谈情形→收到通知后的应对 |
| account_adjustment | 核算风险化解-1.1 | 收入核算不合规→账务调整 |
| account_adjustment | 核算风险化解-1.3 | 费用核算不合规→进项转出 |
| compliance_fix | 企业注销19指南-实操01 | 其他应付款挂账→五种合规处理方法 |
| compliance_fix | 税务稽查全流程-4.1 | 稽查发现问题→补税+滞纳金处理 |
| declaration_adjustment | 核算风险化解-3.3 | 税务合规化操作→纳税调整 |
| tax_payment | 成熟期33指南-实操03 | 旅游费→税前扣除→个税申报 |
| compliance_fix | 风险防御体系-1-3 | 典型案例→企业防御策略→整改措施 |

### 4.2 代码落地

**新建**：`app/services/actions.py` — ActionService CRUD + get_actions_for_rule
**新建**：`app/api/actions.py` — 6 个 REST 端点
**新建**：`app/tests/test_actions.py` — ~15 个测试
**新建**：`data/seed_v11_data.py` — Actions 种子数据部分（15 条，每条标注来源文章）
**修改**：`app/main.py` — 注册 actions router
**修改**：`data/seed_data.py` — try/except 加载 seed_v11_data

### 4.3 Actions 与已有本体的关联

每条 Action 通过以下方式关联到已有知识：
- `trigger_rule_id` → `kg_rules.id`（触发该 Action 的 IF-THEN 规则）
- `legal_basis_id` → `kg_nodes.id`（法律依据指向 axiom 节点）
- 边类型 `triggers`：rule → action
- 边类型 `affects`：action → enterprise/parameter
- 边类型 `requires`：action → action（前置依赖）

---

## Phase 5: ABox 管线端到端

**新建**：`app/tests/test_abox_pipeline.py`
- 用一篇文章库中的真实章节（如"注销指南-实操01"节选）作为 raw_material
- Base64 上传 → extract（mock LLM）→ classify → staging → build node
- 验证完整证据链可追溯

**新建**：`data/seed_v11_data.py` — 1 条样本 raw_material（来自文章库真实内容摘要）

---

## Phase 6: 前端 Actions 页面

**新建**：
- `frontend/src/app/(app)/actions/page.tsx`
- `frontend/src/components/actions/ActionsLayout.tsx`
- `frontend/src/components/actions/ActionCard.tsx`

**修改**：
- `frontend/src/components/layout/Sidebar.tsx` — +1 导航项
- `frontend/src/types/api.ts` — +Action 类型

---

## 文件变更汇总

| 文件 | 操作 | 阶段 |
|------|------|------|
| `data/action_sources.json` | 新建 | Phase 0 |
| `app/db_migrations.py` | 新建 | Phase 1 |
| `app/main.py` | 修改 | Phase 1, 4 |
| `data/seed_v11_data.py` | 新建 | Phase 2, 3, 4, 5 |
| `data/seed_data.py` | 修改 | Phase 2 |
| `app/services/actions.py` | 新建 | Phase 4 |
| `app/api/actions.py` | 新建 | Phase 4 |
| `app/tests/test_actions.py` | 新建 | Phase 4 |
| `app/tests/test_abox_pipeline.py` | 新建 | Phase 5 |
| `frontend/src/app/(app)/actions/page.tsx` | 新建 | Phase 6 |
| `frontend/src/components/actions/ActionsLayout.tsx` | 新建 | Phase 6 |
| `frontend/src/components/actions/ActionCard.tsx` | 新建 | Phase 6 |
| `frontend/src/components/layout/Sidebar.tsx` | 修改 | Phase 6 |
| `frontend/src/types/api.ts` | 修改 | Phase 6 |

---

## 验证

```bash
# Phase 1: Schema 修复
python3 -c "PRAGMA table_info(knowledge_blocks)" → credibility 列存在

# Phase 2-4: 种子数据
python3 data/seed_data.py
python3 -c "SELECT COUNT(*) FROM actions" → 15
python3 -c "SELECT action_type, COUNT(*) FROM actions GROUP BY action_type" → 6 种全有

# Phase 4: API
curl http://localhost:8070/api/actions → 返回 15 条
curl http://localhost:8070/api/actions/for-rule/1 → 返回关联 actions

# 全部测试
python3 -m pytest app/tests/ -v  → ~230 tests, 0 failures

# Phase 6: 前端
cd frontend && npm run build  → 无报错
npx playwright test → 33 tests passed (新增 actions 页面 1 个)
```
