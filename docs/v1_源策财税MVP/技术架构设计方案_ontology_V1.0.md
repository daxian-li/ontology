# 技术架构设计方案 — OOE + YCA V0.1 MVP

> 版本：V1.0 | 日期：2026-07-15 | 状态：Step 2 架构定楼层
> 来源：`docs/v1_源策财税MVP/结构化需求文档_ontology_V1.0.md` + `docs/整体方案_ontology_V3.0.md`
> 定位：Step 2 交付物。定义 YCA+OOE 的目录结构、技术选型、系统架构、后端设计、前端设计、前后端契约和部署方案。

---

## §1 项目概述与架构目标

### 1.1 产品定位

**源策（YCA）**是面向中小企业的本体驱动的企业决策Agent，对外呈现为财税决策顾问。
**OOE（OntoOrigin Engine）**是底层本体引擎，提供知识采集→梳理→建设→存储→推理全链路能力。

### 1.2 V0.1 MVP 范围

| 维度 | 规模 |
|------|------|
| 功能域 | 6 个（采集/梳理/建设/存储/推理/决策Agent） |
| 在研 REQ | 30 个（P0=26, P1=4） |
| MVP 场景 | 6 个（A 进项税/B 费用扣除/C 薪酬个税/D 发票合规/E 优惠发现/F 留抵退税） |
| KG 节点 | ~33（15 axiom + 18 theorem） |
| 知识块 | ~45 |
| 部署 | Docker Compose 单机 |

### 1.3 架构原则

| 原则 | 说明 |
|------|------|
| 单人优先 | 优先标准库，少用框架，能用 SQLite 不用 PostgreSQL |
| 构建时/运行时分离 | 知识生产（批量/离线）和知识消费（实时/<3s）物理分线 |
| 零运维 | 无 Neo4j/MySQL/Redis/消息队列，全部嵌入式 |
| 先验后标 | 每个模块有独立可运行的验证标准 |
| 目录红线 | 严禁新增顶层目录，严禁跨层调用 |

### 1.4 端口段

| 服务 | 端口 |
|------|:---:|
| 后端 (FastAPI) | 8070 |
| 前端 (Next.js) | 3070 |
| Nginx 反向代理 | 8150 |

---

## §2 目录结构

```
ontology/
├── app/                              # 后端 Python FastAPI
│   ├── main.py                       # FastAPI 入口 + lifespan + CORS
│   ├── config.py                     # 集中配置（环境变量/Keychain/DB路径）
│   ├── api/                          # API 路由层（薄层，只做参数校验+调用 service）
│   │   ├── __init__.py
│   │   ├── collect.py                # C1-C3 采集端点
│   │   ├── organize.py               # O0-O4 梳理端点
│   │   ├── build.py                  # B1-B4 建设端点
│   │   ├── reason.py                 # R1-R5 推理端点
│   │   ├── decide.py                 # D1/D2/D4 决策端点（POST /ask）
│   │   ├── enterprise.py             # 企业管理端点
│   │   ├── knowledge.py              # 知识浏览端点
│   │   └── system.py                 # 健康检查/状态/配置
│   ├── models/                       # SQLAlchemy 数据模型
│   │   ├── __init__.py
│   │   ├── base.py                   # 共享基类 + 通用字段
│   │   ├── raw_materials.py          # raw_materials / structured_data
│   │   ├── candidates.py             # candidates / review_events
│   │   ├── kg_nodes.py               # kg_nodes / kg_edges
│   │   ├── knowledge_blocks.py       # knowledge_blocks
│   │   ├── derived_params.py         # derived_params
│   │   ├── kg_rules.py               # kg_rules / kg_rule_conflicts
│   │   ├── staging.py                # staging_facts
│   │   ├── enterprise.py             # enterprises / tenants / users
│   │   ├── actions.py                # actions
│   │   ├── episodic.py               # episodic_memory
│   │   ├── extraction.py             # few_shot_examples / extraction_metrics
│   │   └── golden_set.py             # golden_set_questions / golden_set_results
│   ├── services/                     # 业务逻辑层（核心）
│   │   ├── __init__.py
│   │   ├── collection.py             # C1/C2/C2a/C3: 文档解析+LLM提取+结构化导入
│   │   ├── organization.py           # O1/O2/O2a/O3/O4: 去重+消歧+分类+层级
│   │   ├── building.py               # B1/B1a/B2: 节点创建+分层判定+边创建
│   │   ├── staging.py                # B1b: 暂存门禁 V1-V4 + 发布/回滚
│   │   ├── reasoning.py              # R1/R2/R3/R4: 约束校验+分类推理+规则匹配+图遍历
│   │   ├── conflict_detector.py      # R5: L1构建时+L2运行时冲突检测
│   │   ├── ripple.py                 # R11: 定理变更涟漪扫描+重验证+通知
│   │   ├── golden_set_validator.py   # R13: Golden Set 回归测试+变更阻断
│   │   ├── deciding.py               # D1/D2: OAG管线+意图解析+检索+合成
│   │   ├── calculator.py             # D1a: Python AST 计算器沙箱
│   │   ├── dual_model.py             # C2a: Kimi+DeepSeek 双模型提取+仲裁
│   │   ├── search.py                 # ChromaDB + FTS5 统一检索
│   │   ├── schema_validator.py       # B4: YAML Schema 加载+校验
│   │   └── feedback.py               # D4: 👍/👎 反馈处理
│   ├── common/                       # 公共工具
│   │   ├── __init__.py
│   │   ├── database.py               # SQLite 连接管理 + FTS5 初始化
│   │   ├── chroma_client.py          # ChromaDB 单例客户端
│   │   ├── llm_client.py             # 多模型 LLM 统一接口（Kimi/DeepSeek/Qwen3）
│   │   ├── id_generator.py           # 统一 ID 生成
│   │   ├── yaml_loader.py            # TBox YAML Schema 加载器
│   │   ├── security.py               # API Token 鉴权
│   │   └── logger.py                 # 结构化日志
│   └── tests/                        # pytest 单元测试
│       ├── conftest.py               # 测试夹具（已有）
│       ├── test_collection.py
│       ├── test_organization.py
│       ├── test_building.py
│       ├── test_staging.py
│       ├── test_reasoning.py
│       ├── test_deciding.py
│       ├── test_calculator.py
│       ├── test_ripple.py
│       ├── test_golden_set.py
│       └── test_search.py
│
├── frontend/                         # Next.js 14 + React 18
│   └── src/
│       ├── app/                      # App Router 页面
│       │   ├── layout.tsx            # 根布局（源策 YCA 品牌 + AuthGuard）
│       │   ├── page.tsx              # 登录页
│       │   ├── dashboard/            # /dashboard — 对话主页
│       │   ├── report/[thread_id]/   # /report/[id] — 决策报告
│       │   ├── knowledge/            # /knowledge — 企业本体管理
│       │   ├── review/               # /review — 候选审核工作台
│       │   └── settings/             # /settings — 设置
│       └── components/
│           ├── layout/               # Sidebar / TopBar / AuthGuard
│           ├── chat/                 # ChatInput / MessageList / UserMessage / AgentMessage
│           ├── cards/                # DecisionCard / EvidenceChain / RiskLabel / ActionBar
│           ├── review/               # ReviewWorkbench / CandidatePanel / ConflictPanel
│           ├── knowledge/            # OntologyCanvas (React Flow) / EnterpriseProfile
│           ├── ui/                   # shadcn/ui 基础组件
│           └── shared/               # LoadingSpinner / EmptyState / ErrorState
│
├── data/                             # 运行时数据
│   ├── schemas/                      # TBox YAML Schema（Git 版本管理）
│   ├── seed/                         # 种子知识库（15 axiom + 18 theorem）
│   └── enterprises/                  # 按企业的 SQLite 文件
│
├── docs/                             # 设计文档
│   └── v1_源策财税MVP/               # V0.1 迭代文档
│       ├── 结构化需求文档_ontology_V1.0.md
│       ├── 技术架构设计方案_ontology_V1.0.md  # 本文档
│       └── 前端视觉原型_ontology_V1.0.html
│
├── deploy/                           # 部署
│   ├── docker-compose.yml
│   ├── Dockerfile.backend
│   ├── Dockerfile.frontend
│   ├── nginx.conf
│   └── 发版流程.md
│
└── memory/                           # 会话记忆（已有）
```

---

## §3 技术选型

### 3.1 选型总表

| 层 | 技术 | 版本 | 理由 | 放弃方案 |
|---|------|------|------|---------|
| 后端框架 | FastAPI | 0.115+ | 原生 async、Pydantic v2 深度集成、OpenAPI 自动生成、轻量 | Django（太重）、Flask（无 async） |
| 图计算 | NetworkX | 3.4+ | 纯 Python、零服务依赖、33 节点 BFS 微秒级、单人可调试 | Neo4j（需 JVM 服务，MVP 33 节点杀鸡用牛刀） |
| 向量库 | ChromaDB | 0.5+ | 嵌入式模式、1024-dim、Python 原生 SDK、tax-coach-eval 已验证 | Milvus（需 4GB+ RAM 独立部署）、Pinecone（付费 SaaS） |
| 结构化存储 | SQLite + FTS5 | 3.45+ | 零运维、单文件、FTS5 全文搜索、百万级三元组性能足够、企业隔离天然 | PostgreSQL（需独立服务，MVP 过度设计） |
| Schema 存储 | YAML | — | 人类可读写、Git diffable、无解析器依赖、标准库 | JSON Schema（非技术人员难读）、OWL/RDF XML（不可读） |
| 规则引擎 | 自研 Rete-lite | — | IF-THEN 模式匹配、确定性推理、无外部依赖、~25 条规则规模 | PyKnow（2020 年停止维护）、Drools（JVM 依赖） |
| 计算器沙箱 | Python ast | stdlib | AST 白名单遍历、无需自定义解析器、100ms 超时保护 | RestrictedPython（停止维护）、eval()（不安全） |
| 双模型 LLM | Kimi + DeepSeek | — | 中文财税理解力强、成本可控、双模型 + 一致性判分 → 幻觉率 ~15%→~5% | GPT-4（贵+延迟）、Qwen3（备选） |
| 前端框架 | Next.js 14 + React 18 | 14.2+ | App Router、Server Components、中文社区大 | Remix（生态小）、Vue（中文 UI 库少） |
| 样式 | Tailwind 3.4 + shadcn/ui | 3.4+ | Utility-first、Design Token 可配置、shadcn/ui 无障碍原语 | Ant Design（重、风格固定）、MUI（非中文审美） |
| 图谱可视化 | React Flow | 11+ | 声明式 Node/Edge API、内置 Pan/Zoom、广泛使用 | Cytoscape.js（命令式 API）、D3（太底层） |
| 部署 | Docker Compose | 3.8+ | 单 YAML、3 服务、零外部依赖 | Kubernetes（单人开发 V0.1 严重过度） |

### 3.2 关键选型论证

**Graph: NetworkX vs Neo4j**

| 维度 | NetworkX | Neo4j | 结论 |
|------|----------|-------|------|
| 部署复杂度 | pip install | JVM 11+ + 独立服务 | NetworkX 胜 |
| MVP 规模 (33 节点 BFS) | <1ms | <1ms | 持平 |
| 单人可调试 | ✅ Python 直接调试 | ❌ 需 Cypher 查询 | NetworkX 胜 |
| 百万级节点扩展 | 可接受（单机） | 更优 | V1.0 迁移评估 |
| 开发效率 | 无 Schema 迁移 | 需管理索引/约束 | NetworkX 胜 |

**结论**：MVP 采用 NetworkX。图以 SQLite 邻接表存储，NetworkX 按需加载做 BFS 遍历。V1.0 若节点超 10 万，评估 Neo4j 迁移（SQL 接口兼容，迁移成本可控）。

**Vector: ChromaDB vs Milvus**

| 维度 | ChromaDB (embedded) | Milvus (standalone) | 结论 |
|------|---------------------|---------------------|------|
| 部署 | 无独立服务 | etcd + MinIO + Pulsar | ChromaDB 胜 |
| 内存需求 | ~100MB | 4GB+ | ChromaDB 胜 |
| MVP 规模 (~100 文档块) | 毫秒级 | 毫秒级 | 持平 |
| tax-coach-eval 验证 | ✅ 已验证 152K 原材料 | ❌ 未验证 | ChromaDB 胜 |
| 千万级向量扩展 | 性能下降 | 更优 | V1.0 评估 |

**结论**：MVP 采用 ChromaDB 嵌入式模式。`chroma_client.py` 直接从 tax-coach-eval 复用。V1.0 云端若向量数突破 10 万，评估 Milvus 迁移。

---

## §4 系统架构

### 4.1 构建时架构：Ontology Factory（知识生产）

```
[Entry 1: 文档上传]                   [Entry 2: 结构化导入]
  PDF/Word/MD/HTML/Excel                CSV/Excel + 字段映射
       |                                       |
       v                                       v
┌─────────────────────────────────────────────────────────┐
│ COLLECT 采集管线                              raw_materials  │
│  C1: DocumentParser (pdfplumber/openpyxl/markdown)          │
│  C2: LLMExtractor (JSON Schema 约束输出)                   │
│  C2a: DualModelArbiter (Kimi∥DeepSeek → MATCH/CONFLICT)   │
│  C3: StructuredImporter (CSV/Excel 列映射+校验)             │
└──────────────────────────┬──────────────────────────────┘
                           │ source_span + confidence
                           v
┌─────────────────────────────────────────────────────────┐
│ ORGANIZE 梳理管线                                candidates │
│  O1: ExactDedup (MD5 name+type+source_span)                 │
│  O2: SemanticDedup (ChromaDB cosine >0.95)                  │
│  O2a: EntityDisambiguator (4-factor weighted score)         │
│  O3: Classifier (LLM domain→cluster→block)                  │
│  O4: HierarchyInferrer (is_a 传递推理)                       │
│  O0: ReviewWorkbench (Y/N/E/M/Space 键盘操作)                │
└──────────────────────────┬──────────────────────────────┘
                           │ approved candidates
                           v
┌─────────────────────────────────────────────────────────┐
│ BUILD 建设管线                      kg_nodes + kg_edges + blocks │
│  B1a: TierClassifier (axiom/theorem/corollary 系统建议+人工确认) │
│  B1: NodeCreator (candidate → kg_node + YAML Schema)         │
│  B2: EdgeCreator (8 core + 4 app edge types)                 │
│  B4: SchemaValidator (YAML startup validation)               │
└──────────────────────────┬──────────────────────────────┘
                           │ staging batch
                           v
┌─────────────────────────────────────────────────────────┐
│ STAGING 暂存门禁                                staging_facts │
│  V1: Reference integrity (evidence_id + FK valid)          │
│  V2: Repeal consistency (废止法规不产生新节点)              │
│  V3: Type compatibility (entity_type/edge_type TBox校验)   │
│  V4: Domain consistency (同域内无矛盾)                      │
│  R13: Golden Set 回归 (critical<80→阻断; normal<80→告警)   │
│  通过 → publish / 失败 → rollback (全量回滚)               │
└──────────────────────────┬──────────────────────────────┘
                           │ published
                           v
┌─────────────────────────────────────────────────────────┐
│ PRODUCTION 生产存储           SQLite + ChromaDB + YAML        │
│  S1: Triple storage (SQLite+FTS5 / ChromaDB / YAML)        │
│  S2: Dual isolation (enterprise local + industry ref)      │
│  S3: TBox/ABox physical separation                         │
│  S4: Bidirectional lineage (raw_material → answer)         │
└─────────────────────────────────────────────────────────┘
```

### 4.2 运行时架构：OAG Pipeline（知识消费）

```
User: "公司买办公电脑开的专票能抵扣进项吗？"
  │
  ▼
┌─────────────────────────────────────────┐
│ INTENT 意图层 (I1-I4 四级路由)              │
│  I1: Keyword+Regex (60%) → "抵扣"→进项税  │
│  I2: Light LLM (25%) → 二分类路由          │
│  I3: Deep LLM (10%) → 完整意图+实体消歧    │
│  I4: Clarify (5%) → 反问用户补充信息       │
└──────────────┬──────────────────────────┘
               │ structured intent
               ▼
┌─────────────────────────────────────────┐
│ ORCHESTRATION 编排层 (8 策略自动选择)       │
│  S1 Query | S2 Rule | S3 Calc | S4 Risk  │
│  S5 Compare | S6 Operation | S7 Compliance│
│  S8 Comprehensive                        │
│  → 并行检索 → 去重合并 → 重排序 → 窗口分配  │
└──────────────┬──────────────────────────┘
               │ retrieval plan
               ▼
┌─────────────────────────────────────────┐
│ MATCHING 匹配层 (4 类记忆并行)              │
│  Working: 当前对话上下文 (内存 dict)        │
│  Semantic: ChromaDB top-5 + FTS5 keyword │
│  KG: BFS 2-hop from anchor node [M3]     │
│  Episodic: 历史成功/失败案例               │
│  Procedural: 操作模板库                   │
└──────────────┬──────────────────────────┘
               │ context window
               ▼
┌─────────────────────────────────────────┐
│ REASONING 推理引擎 (LLM 不参与计算)         │
│  RuleMatcher: Rete-lite IF-THEN 匹配 [R3]│
│  KGTraverser: BFS derives_from/constrains│
│                  等边 2 跳展开 [R4]       │
│  ConstraintValidator: satisfied/violated  │
│                      /unknown [R1]        │
│  Calculator: AST 白名单+100ms超时 [D1a]   │
│  ConflictDetector: L2 触发规则两两比对 [R5]│
└──────────────┬──────────────────────────┘
               │ reasoning results
               ▼
┌─────────────────────────────────────────┐
│ COVERAGE CHECK 覆盖度检查                  │
│  ≥90% → 直接回答，高置信度                 │
│  60-90% → 列出不确定项，降置信度           │
│  <60% → 反问用户补充信息                   │
└──────────────┬──────────────────────────┘
               │ approved for synthesis
               ▼
┌─────────────────────────────────────────┐
│ LLM SYNTHESIS 受约束合成                   │
│  结论必须与规则引擎一致                     │
│  法规条文必须引用原文                       │
│  不确定项必须明确列出                       │
│  置信度必须反映覆盖度                       │
└──────────────┬──────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────┐
│ DECISION CARD → YCA Frontend              │
│  ConclusionBadge + CalculationTable       │
│  + EvidenceChain + RiskLabel              │
│  + UncertaintyBlock + ActionList          │
└─────────────────────────────────────────┘
```

### 4.3 反馈闭环 + 涟漪效应（R11）

```
Runtime → Build-Time:
  👍 → knowledge_blocks.quality_score +0.1
  👎 + 纠正 → episodic_memory 记录 → 下次检索比对
  coverage <60% → 知识缺口标记 → 自动创建采集任务
  连续 3 次低置信度 → 告警 → 优先回填

知识变更涟漪效应（R11）:
  axiom/theorem 变更（deprecated/updated/新增 supersedes）
    → RippleScanner: 反向 BFS（constrains/depends_on/applies_to 入边）
    → 找到受影响推论(corollary) + 受影响规则(kg_rules) + 受影响参数(derived_params)
    → RippleValidator: 逐一重验证（约束一致性/is_a 兼容性/公式有效性）
    → kg_nodes.status: active → watch → deprecated（涟漪传播）
    → RippleNotifier: 推送变更通知 → 受影响推理结果标记 stale
    → 触发 Golden Set 回归（R13）
```

---

## §5 后端设计

### 5.1 数据模型

#### 表 1: raw_materials（源文档块）

| 列 | 类型 | 约束 | 说明 |
|----|------|------|------|
| id | TEXT PK | NOT NULL | 唯一 ID |
| source_type | TEXT | NOT NULL | document_upload / structured_import |
| file_name | TEXT | — | 原始文件名 |
| file_format | TEXT | — | pdf/docx/md/xlsx/html/csv |
| chunk_index | INTEGER | NOT NULL | 文件内分块序号 |
| chunk_text | TEXT | NOT NULL | 提取文本 |
| metadata | JSON | — | {title_path, doc_number, article_number, dates, decay_signals} |
| evidence_hash | TEXT | — | chunk_text MD5 去重 |
| enterprise_id | TEXT | FK → enterprises.id | 企业归属（NULL=行业参考） |
| status | TEXT | NOT NULL DEFAULT 'raw' | raw / processed / error |
| created_at | TEXT | NOT NULL | ISO 8601 |
| processed_at | TEXT | — | ISO 8601 |

#### 表 2: structured_data（结构化导入）

| 列 | 类型 | 约束 | 说明 |
|----|------|------|------|
| id | TEXT PK | NOT NULL | 唯一 ID |
| source_file | TEXT | NOT NULL | 原始 CSV/Excel 文件名 |
| record_index | INTEGER | NOT NULL | 行序号 |
| mapped_fields | JSON | NOT NULL | {target_field: source_value} |
| enterprise_id | TEXT | FK → enterprises.id | 企业归属 |
| ingestion_batch | TEXT | — | 批次 ID |
| created_at | TEXT | NOT NULL | ISO 8601 |

#### 表 3: candidates（候选统一状态机）

| 列 | 类型 | 约束 | 说明 |
|----|------|------|------|
| id | TEXT PK | NOT NULL | 唯一 ID |
| extraction_batch | TEXT | NOT NULL | 提取批次 ID |
| source_chunk_id | TEXT | FK → raw_materials.id | 源证据 |
| entity_name | TEXT | NOT NULL | 候选实体名 |
| entity_type | TEXT | NOT NULL | Regulation/TaxType/Scenario/Rule/Parameter/Action/Risk |
| definition | TEXT | — | LLM 提取的定义 |
| source_span | TEXT | NOT NULL | 原文精确引用 |
| aliases | JSON | — | [别名1, 别名2] |
| suggested_domain | TEXT | — | LLM 建议域 |
| suggested_cluster | TEXT | — | LLM 建议簇 |
| suggested_block | TEXT | — | LLM 建议块 |
| confidence | REAL | — | 0.0-1.0（双模型一致性导出） |
| model_consensus | TEXT | — | MATCH / CONFLICT / PARTIAL |
| model_a_result | JSON | — | Kimi 提取结果 |
| model_b_result | JSON | — | DeepSeek 提取结果 |
| validation_v1 | BOOLEAN | NOT NULL DEFAULT 0 | 引用完整性通过 |
| validation_v2 | BOOLEAN | NOT NULL DEFAULT 0 | 废止一致性通过 |
| validation_v3 | BOOLEAN | NOT NULL DEFAULT 0 | 类型兼容性通过 |
| validation_v4 | BOOLEAN | NOT NULL DEFAULT 0 | 域一致性通过 |
| status | TEXT | NOT NULL DEFAULT 'candidate' | 状态机（见下方枚举） |
| reviewer | TEXT | — | auto-{rule_id} 或人工 reviewer ID |
| reviewed_at | TEXT | — | ISO 8601 |
| created_at | TEXT | NOT NULL | ISO 8601 |

**候选状态机**：`candidate` → `auto_approved`/`pending_review`/`pending_arbitration`/`dead_letter` → `approved` → `staged`/`staged_auto` → `published` / `rejected`

#### 表 4: review_events（审核审计追踪）

| 列 | 类型 | 约束 | 说明 |
|----|------|------|------|
| id | TEXT PK | NOT NULL | 唯一 ID |
| candidate_id | TEXT | FK → candidates.id | 目标候选 |
| action | TEXT | NOT NULL | APPROVE / MODIFY / REJECT / MERGE / SKIP |
| original_json | JSON | — | 审核前状态 |
| modified_json | JSON | — | 审核后状态 |
| reviewer_id | TEXT | NOT NULL | 审核人 |
| review_duration_ms | INTEGER | — | 审核耗时 |
| created_at | TEXT | NOT NULL | ISO 8601 |

#### 表 5: kg_nodes（知识图谱节点——仅 axiom/theorem，严禁 corollary）

| 列 | 类型 | 约束 | 说明 |
|----|------|------|------|
| id | TEXT PK | NOT NULL | 唯一节点 ID |
| node_type | TEXT | NOT NULL CHECK(node_type IN ('axiom','theorem')) | 节点类型 |
| domain_id | TEXT | NOT NULL | 域标识（如 B1=VAT） |
| label | TEXT | NOT NULL | 人类可读名称 |
| definition | TEXT | NOT NULL | 精确定义 |
| entity_type | TEXT | NOT NULL FK → TBox registry | 实体类型 |
| legal_ref | TEXT | — | axiom 必填（doc_number + article_number） |
| formula | TEXT | — | theorem 的计算公式 |
| status | TEXT | NOT NULL DEFAULT 'active' | active / watch / deprecated |
| evidence_id | TEXT | NOT NULL FK → raw_materials.id | **必须 NOT NULL**（铁律） |
| quality_score | REAL | DEFAULT 3.0 | 0-5 |
| created_at | TEXT | NOT NULL | ISO 8601 |
| updated_at | TEXT | — | ISO 8601 |

索引：idx_kg_nodes_type (node_type) / idx_kg_nodes_domain (domain_id) / idx_kg_nodes_status (status)

#### 表 6: kg_edges（知识图谱边）

| 列 | 类型 | 约束 | 说明 |
|----|------|------|------|
| id | TEXT PK | NOT NULL | 唯一边 ID |
| head_id | TEXT | NOT NULL FK → kg_nodes.id | 源节点 |
| tail_id | TEXT | NOT NULL FK → kg_nodes.id | 目标节点 |
| edge_type | TEXT | NOT NULL | 8 核心 + 4 应用（见下方枚举） |
| condition | TEXT | — | 边生效条件（可选） |
| evidence_id | TEXT | NOT NULL FK → raw_materials.id | **必须 NOT NULL** |
| created_at | TEXT | NOT NULL | ISO 8601 |

CHECK: head_id != tail_id
索引：idx_kg_edges_head (head_id) / idx_kg_edges_tail (tail_id) / idx_kg_edges_type (edge_type)

**边类型枚举**：
- 8 核心边（入图参与 BFS）：derives_from / sourced_from / constrains / depends_on / applies_to / relates_to / contradicts / supersedes
- 4 应用层边（不入图）：triggers / affects / requires / has_evidence

#### 表 7: knowledge_blocks（知识块——定理 SSOT + 推论/风险/案例/步骤）

| 列 | 类型 | 约束 | 说明 |
|----|------|------|------|
| id | TEXT PK | NOT NULL | 唯一块 ID |
| block_type | TEXT | NOT NULL | definition/rule/calc/threshold/step/risk/example/root |
| domain_id | TEXT | NOT NULL | 域标识 |
| cluster_id | TEXT | — | 簇标识 |
| title | TEXT | NOT NULL | 块标题 |
| content | TEXT | NOT NULL | 全文内容（FTS5 索引） |
| node_id | TEXT | NOT NULL FK → kg_nodes.id | 关联 KG 节点 |
| credibility | TEXT | NOT NULL DEFAULT 'corollary' | theorem(SSOT) / corollary |
| quality_score | REAL | DEFAULT 3.0 | 0-5，反馈驱动更新 |
| view_count | INTEGER | DEFAULT 0 | 使用计数 |
| created_at | TEXT | NOT NULL | ISO 8601 |
| updated_at | TEXT | — | ISO 8601 |

FTS5 索引：knowledge_blocks_fts ON (title, content)

#### 表 8: derived_params（定理/推论参数）

| 列 | 类型 | 约束 | 说明 |
|----|------|------|------|
| id | TEXT PK | NOT NULL | 唯一参数 ID |
| node_id | TEXT | NOT NULL FK → kg_nodes.id | 所属定理 |
| param_name | TEXT | NOT NULL | 参数名 |
| param_value | REAL | NOT NULL | 数值 |
| param_unit | TEXT | — | 单位（%/元/天） |
| effective_from | TEXT | — | 生效起始日 |
| effective_to | TEXT | — | 生效截止日 |
| source_regulation | TEXT | — | 法规出处 |
| created_at | TEXT | NOT NULL | ISO 8601 |

#### 表 9: kg_rules（IF-THEN 确定性规则）

| 列 | 类型 | 约束 | 说明 |
|----|------|------|------|
| id | TEXT PK | NOT NULL | 唯一规则 ID |
| rule_name | TEXT | NOT NULL | 人类可读名称 |
| domain_id | TEXT | NOT NULL | 域标识 |
| rule_level | TEXT | NOT NULL | national/provincial/local/enterprise |
| priority | INTEGER | NOT NULL DEFAULT 0 | 规则优先级（越大越具体） |
| if_condition | TEXT | NOT NULL | 条件表达式（Python 可执行） |
| then_conclusion | TEXT | NOT NULL | 结论 |
| else_conclusion | TEXT | — | 替代结论 |
| exception | TEXT | — | 例外条件 |
| article_ref | TEXT | — | 法规出处 |
| theorem_id | TEXT | — FK → kg_nodes.id | 父定理 |
| status | TEXT | NOT NULL DEFAULT 'active' | active/watch/deprecated |
| created_at | TEXT | NOT NULL | ISO 8601 |

#### 表 10: kg_rule_conflicts（规则冲突记录）

| 列 | 类型 | 约束 | 说明 |
|----|------|------|------|
| id | TEXT PK | NOT NULL | 唯一 ID |
| rule_id_a | TEXT | NOT NULL FK → kg_rules.id | 冲突规则 A |
| rule_id_b | TEXT | NOT NULL FK → kg_rules.id | 冲突规则 B |
| conflict_type | TEXT | NOT NULL | redundant / opposite_conclusion / semantic_conflict / regulation_conflict |
| if_overlap_score | REAL | — | IF 条件 Jaccard 相似度 |
| detected_at | TEXT | NOT NULL | ISO 8601 |
| resolution | TEXT | — | 解决方式 |
| resolved_at | TEXT | — | ISO 8601 |

#### 表 11: staging_facts（暂存门禁）

| 列 | 类型 | 约束 | 说明 |
|----|------|------|------|
| id | TEXT PK | NOT NULL | 唯一 ID |
| batch_id | TEXT | NOT NULL | 批次标识 |
| graph_version | TEXT | NOT NULL | 目标图谱版本 |
| pre_hash | TEXT | NOT NULL | 发布前哈希 |
| post_hash | TEXT | NOT NULL | 预期发布后哈希 |
| fact_type | TEXT | NOT NULL | node / edge / block / rule / param |
| fact_data | JSON | NOT NULL | 完整事实载荷 |
| risk_tier | TEXT | NOT NULL | low / medium / high / sensitive |
| review_rule | TEXT | — | 触发审核规则 |
| reviewer | TEXT | — | auto-{rule_id} 或人工 ID |
| status | TEXT | NOT NULL DEFAULT 'staged' | staged / published / rejected / rolled_back |
| rollback_group | TEXT | — | 批量回滚组 |
| created_at | TEXT | NOT NULL | ISO 8601 |
| published_at | TEXT | — | ISO 8601 |

#### 表 12: enterprises（企业画像）

| 列 | 类型 | 约束 | 说明 |
|----|------|------|------|
| id | TEXT PK | NOT NULL | 企业 ID |
| tenant_id | TEXT | NOT NULL | 所属租户 |
| name | TEXT | NOT NULL | 企业名称 |
| tax_id | TEXT | — | 纳税人识别号 |
| taxpayer_type | TEXT | — | general / small_scale / individual |
| industry | TEXT | — | 行业分类 |
| region | TEXT | — | 注册地 |
| annual_revenue | REAL | — | 最近年度营收 |
| employee_count | INTEGER | — | 员工数 |
| total_assets | REAL | — | 总资产 |
| data_isolation_key | TEXT | NOT NULL | 行级隔离键 |
| db_path | TEXT | NOT NULL | 企业 SQLite 文件路径 |
| created_at | TEXT | NOT NULL | ISO 8601 |

#### 表 13: tenants（多租户组织）

| 列 | 类型 | 约束 | 说明 |
|----|------|------|------|
| id | TEXT PK | NOT NULL | 租户 ID |
| name | TEXT | NOT NULL | 组织名称 |
| plan | TEXT | NOT NULL DEFAULT 'personal' | 订阅计划 |
| created_at | TEXT | NOT NULL | ISO 8601 |

#### 表 14: users（租户用户）

| 列 | 类型 | 约束 | 说明 |
|----|------|------|------|
| id | TEXT PK | NOT NULL | 用户 ID |
| tenant_id | TEXT | NOT NULL FK → tenants.id | 所属租户 |
| username | TEXT | NOT NULL UNIQUE | 登录名 |
| role | TEXT | NOT NULL DEFAULT 'accountant' | admin / accountant / owner / viewer |
| created_at | TEXT | NOT NULL | ISO 8601 |

#### 表 15: actions（结构化动作）

| 列 | 类型 | 约束 | 说明 |
|----|------|------|------|
| id | TEXT PK | NOT NULL | 动作 ID |
| action_type | TEXT | NOT NULL | declaration_adjustment / tax_payment / filing / notification / account_adjustment / compliance_fix |
| trigger_rule_id | TEXT | FK → kg_rules.id | 触发规则 |
| preconditions | JSON | — | [{condition, required}] |
| steps | JSON | NOT NULL | [{step_number, description, auto_or_manual}] |
| effects | JSON | — | [{entity_type, entity_id, field, change}] |
| deadline | TEXT | — | 时限描述 |
| authority | TEXT | NOT NULL | auto / accountant_confirm / admin_approve |
| evidence_required | JSON | — | [{document_type, description}] |
| legal_basis_id | TEXT | FK → kg_nodes.id | 公理引用 |
| created_at | TEXT | NOT NULL | ISO 8601 |

#### 表 16: episodic_memory（反馈纠正）

| 列 | 类型 | 约束 | 说明 |
|----|------|------|------|
| id | TEXT PK | NOT NULL | 唯一 ID |
| source_question | TEXT | NOT NULL | 原始问题 |
| original_answer | JSON | — | 原始回答 |
| correction | TEXT | — | 用户纠正 |
| scenario | TEXT | — | 匹配场景 |
| enterprise_id | TEXT | — FK → enterprises.id | 企业 ID |
| created_at | TEXT | NOT NULL | ISO 8601 |

#### 表 17: few_shot_examples（Few-Shot 示例库）

| 列 | 类型 | 约束 | 说明 |
|----|------|------|------|
| id | TEXT PK | NOT NULL | 唯一 ID |
| extraction_type | TEXT | NOT NULL | entity / relation / rule |
| domain | TEXT | NOT NULL | 域标签 |
| source_span | TEXT | NOT NULL | 原文片段 |
| expected_output | JSON | NOT NULL | 金标提取结果（人工确认过） |
| quality_score | REAL | DEFAULT 4.0 | 0-5 |
| usage_count | INTEGER | DEFAULT 0 | 被选用次数 |
| last_used_at | TEXT | — | ISO 8601 |
| created_at | TEXT | NOT NULL | ISO 8601 |

#### 表 18: extraction_metrics（提取质量仪表盘）

| 列 | 类型 | 约束 | 说明 |
|----|------|------|------|
| id | TEXT PK | NOT NULL | 唯一 ID |
| pipeline_id | TEXT | NOT NULL | 管线标识 |
| batch_id | TEXT | NOT NULL | 批次 ID |
| domain | TEXT | — | 域过滤 |
| extraction_type | TEXT | NOT NULL | entity / relation / rule |
| total_candidates | INTEGER | NOT NULL | 候选总数 |
| auto_passed | INTEGER | NOT NULL | 自动通过数 |
| sent_to_review | INTEGER | NOT NULL | 人工审核数 |
| sent_to_arbitration | INTEGER | NOT NULL | 仲裁数 |
| dead_letter | INTEGER | NOT NULL | 死信数 |
| human_corrected | INTEGER | — | 人工修正数 |
| human_review_minutes | REAL | — | 总审核时间 |
| precision | REAL | — | 精确率 |
| recall | REAL | — | 召回率 |
| f1 | REAL | — | F1 |
| recorded_at | TEXT | NOT NULL | ISO 8601 |

#### 表 19: golden_set_questions（Golden Set 回归问题集 — R13）

| 列 | 类型 | 约束 | 说明 |
|----|------|------|------|
| id | TEXT PK | NOT NULL | 唯一 ID |
| question | TEXT | NOT NULL | 标准测试问题 |
| expected_conclusion | TEXT | NOT NULL | 期望结论（绿/黄/红） |
| expected_domain | TEXT | NOT NULL | 期望知识域 |
| expected_key_axioms | JSON | NOT NULL | 必须引用的公理 ID 列表 |
| expected_key_theorems | JSON | — | 应引用的定理 ID 列表 |
| acceptable_answers | JSON | — | 可接受的回答变体 |
| severity | TEXT | NOT NULL DEFAULT 'normal' | normal / critical（critical 失败阻断发布） |
| last_score | REAL | — | 最近一次评分（0-100） |
| last_tested_at | TEXT | — | ISO 8601 |
| created_at | TEXT | NOT NULL | ISO 8601 |

索引：idx_gs_severity (severity)

**R13 机制**：每次知识变更（新节点/边/规则发布）后触发 Golden Set 回归：
1. 遍历 golden_set_questions 全部问题
2. 逐题调用 POST /api/ask 获取当前答案
3. 比对 expected_conclusion + expected_key_axioms
4. 评分：conclusion 匹配 + axiom 覆盖度（0-100）
5. critical 题 < 80 分 → **阻断发布**；normal 题 < 80 分 → **告警但允许发布**
6. 回归结果写入 `golden_set_results` 表

#### 表 20: golden_set_results（Golden Set 回归结果 — R13）

| 列 | 类型 | 约束 | 说明 |
|----|------|------|------|
| id | TEXT PK | NOT NULL | 唯一 ID |
| run_id | TEXT | NOT NULL | 回归批次 ID |
| question_id | TEXT | NOT NULL FK → golden_set_questions.id | 测试问题 |
| graph_version | TEXT | NOT NULL | 图谱版本哈希 |
| actual_conclusion | TEXT | — | 实际结论 |
| actual_evidence_chain | JSON | — | 实际证据链 |
| conclusion_match | BOOLEAN | NOT NULL | 结论是否匹配 |
| axiom_coverage | REAL | NOT NULL | 公理覆盖率（0-1） |
| overall_score | REAL | NOT NULL | 综合评分（0-100） |
| passed | BOOLEAN | NOT NULL | 是否通过（≥60） |
| created_at | TEXT | NOT NULL | ISO 8601 |

索引：idx_gsr_run (run_id) / idx_gsr_question (question_id)

### 5.2 Service 模块

```
app/services/
├── collection.py          # C1/C2/C2a/C3: 文档解析+LLM提取+结构化导入
│   DocumentParser        → C1: PDF/Word/MD/Excel/HTML → raw_materials
│   DualModelExtractor    → C2+C2a: Kimi+DeepSeek → candidates
│   StructuredImporter    → C3: CSV/Excel 列映射+校验 → candidates
│
├── organization.py        # O0/O1/O2/O2a/O3/O4: 去重+消歧+分类+层级
│   Deduplicator          → O1: MD5 exact + O2: ChromaDB semantic
│   Disambiguator         → O2a: 4-factor weighted score
│                            Score = 0.45×name_sim + 0.2×type_match + 0.2×domain_match + 0.15×neighbor_sim
│                            财税增强因子：law_level(0-30) + extraction_quality(0-20) + recency(0-30)，max +80
│                            ≥0.85 → 自动合并 | 0.60-0.85 → 人工判定 | <0.60 → 独立实体
│   Classifier            → O3: LLM domain→cluster→block
│   HierarchyInferrer     → O4: is_a 传递推理 + 冗余消除
│   ReviewManager         → O0: 候选列表/审批/拒绝/合并
│
├── building.py            # B1/B1a/B2: 节点创建+分层判定+边创建
│   NodeCreator           → B1: candidate → kg_nodes + YAML Schema
│   TierClassifier        → B1a: axiom/theorem/corollary 系统建议+人工确认
│   EdgeCreator           → B2: confirmed_relations → kg_edges
│
├── staging.py             # B1b: 暂存门禁 V1-V4 + 发布/回滚
│   StagingGate           → 批次管理+V1-V4校验+publish/rollback
│
├── reasoning.py           # R1/R2/R3/R4: 约束校验+分类推理+规则匹配+图遍历
│   ConstraintValidator   → R1: 一致性+is_a传递性+基数约束
│   ClassReasoner         → R2: TBox is_a 传递分类推理
│   RuleMatcher           → R3: Rete-lite IF-THEN 模式匹配
│   KGTraverser           → R4: BFS 2-hop from anchor node
│
├── conflict_detector.py   # R5: L1 构建时扫描 + L2 运行时逐对比较
│
├── ripple.py              # R11: 定理变更涟漪扫描+重验证+通知
│   │   RippleScanner      → 定理变更→反向BFS找受影响推论/规则
│   │   RippleValidator    → 受影响项逐一重验证（约束/一致性）
│   │   RippleNotifier     → 标记 watch/deprecated + 通知下游
│
├── golden_set_validator.py # R13: Golden Set 回归+变更阻断
│   │   GoldenSetRunner    → 遍历 golden_set_questions 全部问题
│   │   AnswerComparator   → 比对 conclusion + axiom coverage
│   │   PublishBlocker     → critical < 80 → 阻断；normal < 80 → 告警
│
├── deciding.py            # D1/D2: OAG管线+意图解析+检索+合成
│   IntentParser          → D1: I1-I4 四级路由
│   StrategySelector      → D1: S1-S8 自动选择
│   KnowledgeRetriever    → D1: 并行多记忆检索
│   CoverageChecker       → D1: 覆盖度评分+路由决策
│   LLMSynthesizer        → D1: 受约束 LLM 合成
│   DecisionCardBuilder   → D2: 结构化 JSON 输出
│
├── calculator.py          # D1a: Python AST 计算器沙箱
├── dual_model.py          # C2a: Kimi+DeepSeek 双模型提取+仲裁器
├── search.py              # ChromaDB + FTS5 统一检索
├── schema_validator.py    # B4: YAML Schema 启动加载+校验
└── feedback.py            # D4: 👍/👎 反馈处理
```

### 5.3 API 端点清单

#### System（system.py）

| 方法 | 路径 | 说明 | Auth |
|------|------|------|:---:|
| GET | /health | 健康检查 | No |
| GET | /status | 系统状态（节点/边/块计数） | Token |
| GET | /config | 当前配置摘要 | Admin |

#### Collect（collect.py）

| 方法 | 路径 | 说明 | Auth | REQ |
|------|------|------|:---:|:---:|
| POST | /api/collect/documents | 上传文档解析 | Token | C1 |
| POST | /api/collect/extract/{chunk_id} | 触发 LLM 提取 | Token | C2 |
| POST | /api/collect/extract-batch | 批量双模型提取 | Token | C2a |
| POST | /api/collect/import/structured | CSV/Excel 结构化导入 | Token | C3 |
| GET | /api/collect/raw-materials | raw_materials 列表（分页） | Token | — |
| GET | /api/collect/raw-materials/{id} | raw_material 详情 | Token | — |
| GET | /api/collect/batches | 提取批次列表 | Token | — |
| GET | /api/collect/few-shots | Few-Shot 示例列表（按 extraction_type/domain 过滤） | Token | C2b |
| POST | /api/collect/few-shots | 从候选提升为 Few-Shot（人工确认后） | Token | C2b |
| GET | /api/collect/few-shots/{id} | Few-Shot 详情 | Token | C2b |
| PUT | /api/collect/few-shots/{id} | 更新 Few-Shot 示例内容 | Token | C2b |
| DELETE | /api/collect/few-shots/{id} | 淘汰低质量 Few-Shot | Token | C2b |
| POST | /api/collect/few-shots/retire-stale | 淘汰过期 Few-Shot（quality<阈值 或 长期未使用） | Token | C2b |

#### Organize（organize.py）

| 方法 | 路径 | 说明 | Auth | REQ |
|------|------|------|:---:|:---:|
| GET | /api/organize/candidates | 候选列表（状态/域/类型过滤） | Token | O0 |
| GET | /api/organize/candidates/{id} | 候选详情（含源文上下文） | Token | O0 |
| POST | /api/organize/candidates/{id}/review | 提交审核（approve/modify/reject/merge） | Token | O0 |
| POST | /api/organize/candidates/batch-review | 批量审核 | Token | O0 |
| POST | /api/organize/dedup/run | 执行去重 | Token | O1/O2 |
| POST | /api/organize/disambiguate | 实体消歧评分 | Token | O2a |
| POST | /api/organize/classify/{id} | 请求分类建议 | Token | O3 |
| POST | /api/organize/hierarchy/infer | 执行 is_a 推理 | Token | O4 |
| GET | /api/organize/review-events | 审核事件列表 | Token | — |
| GET | /api/organize/stats | 候选统计（按状态/域/类型） | Token | — |

#### Build（build.py）

| 方法 | 路径 | 说明 | Auth | REQ |
|------|------|------|:---:|:---:|
| POST | /api/build/nodes | 从 approved 候选创建节点 | Token | B1 |
| POST | /api/build/layer-judgment/{id} | 提交分层判定 | Token | B1a |
| POST | /api/build/edges | 从 approved 关系创建边 | Token | B2 |
| POST | /api/build/staging/batch | 创建暂存批次 | Token | B1b |
| POST | /api/build/staging/publish/{batch_id} | 发布批次 | Token | B1b |
| POST | /api/build/staging/rollback/{batch_id} | 回滚批次 | Token | B1b |
| POST | /api/build/schema/validate | 运行 Schema 校验 | Token | B4 |
| GET | /api/build/nodes | KG 节点列表（分页/过滤） | Token | — |
| GET | /api/build/nodes/{id} | 节点详情（含边+块） | Token | — |
| GET | /api/build/edges | KG 边列表（分页/过滤） | Token | — |
| GET | /api/build/staging/batches | 暂存批次列表 | Token | — |

#### Reason（reason.py）

| 方法 | 路径 | 说明 | Auth | REQ |
|------|------|------|:---:|:---:|
| POST | /api/reason/match-rules | 匹配规则 | Token | R3 |
| POST | /api/reason/traverse | BFS 遍历 | Token | R4 |
| POST | /api/reason/validate | 一致性检查 | Token | R1 |
| POST | /api/reason/classify | 分类推理 | Token | R2 |
| POST | /api/reason/detect-conflicts | 新规则冲突检测 | Token | R5 |
| GET | /api/reason/conflicts | 冲突列表 | Token | R5 |
| POST | /api/reason/ripple/scan | 涟漪扫描：给定节点变更→找受影响项 | Token | R11 |
| POST | /api/reason/ripple/validate | 涟漪重验证：受影响项逐一校验 | Token | R11 |
| POST | /api/reason/golden-set/run | Golden Set 回归：全量问题→评分→阻断判定 | Token | R13 |
| GET | /api/reason/golden-set/questions | Golden Set 问题列表 | Token | R13 |
| POST | /api/reason/golden-set/questions | 添加 Golden Set 问题 | Admin | R13 |
| PUT | /api/reason/golden-set/questions/{id} | 更新 Golden Set 问题 | Admin | R13 |
| DELETE | /api/reason/golden-set/questions/{id} | 删除 Golden Set 问题 | Admin | R13 |
| GET | /api/reason/golden-set/results | 回归结果历史列表 | Token | R13 |

#### Decide（decide.py）

| 方法 | 路径 | 说明 | Auth | REQ |
|------|------|------|:---:|:---:|
| POST | /api/ask | **核心：问题→决策卡片** | Token | D1/D2 |
| POST | /api/ask/feedback/{thread_id} | 提交 👍/👎 反馈 | Token | D4 |
| GET | /api/ask/threads | 对话线程列表 | Token | — |
| GET | /api/ask/threads/{id} | 线程历史 | Token | — |
| POST | /api/ask/calculate | 计算器沙箱求值 | Token | D1a |
| GET | /api/ask/coverage/{thread_id} | 最近回答覆盖度 | Token | — |

#### Enterprise（enterprise.py）

| 方法 | 路径 | 说明 | Auth |
|------|------|------|:---:|
| GET | /api/enterprises | 当前租户企业列表 | Token |
| POST | /api/enterprises | 创建企业 | Token |
| GET | /api/enterprises/{id} | 企业详情 | Token |
| PUT | /api/enterprises/{id} | 更新企业画像 | Token |

#### Knowledge（knowledge.py）

| 方法 | 路径 | 说明 | Auth |
|------|------|------|:---:|
| GET | /api/knowledge/search | 语义搜索知识块 | Token |
| GET | /api/knowledge/graph | KG 子图数据（可视化用） | Token |
| GET | /api/knowledge/blocks/{id} | 知识块详情 | Token |
| GET | /api/knowledge/lineage/{node_id} | 溯源链（answer→rule→axiom→regulation） | Token |

### 5.4 API 响应封装

```json
// 成功：
{ "status": "ok", "data": {...}, "meta": {"page": 1, "page_size": 20, "total": 100} }

// 错误：
{ "status": "error", "error": {"code": "VALIDATION_ERROR", "message": "...", "details": [...]} }
```

**错误码**：

| Code | HTTP | 说明 |
|------|:---:|------|
| VALIDATION_ERROR | 422 | 请求校验失败 |
| NOT_FOUND | 404 | 资源不存在 |
| UNAUTHORIZED | 401 | Token 缺失/无效 |
| LLM_TIMEOUT | 504 | LLM API 超时（已重试 1 次后） |
| EXTRACTION_FAILED | 500 | LLM 提取失败 |
| STAGING_GATE_FAILED | 422 | 暂存门禁驳回 |
| CALCULATOR_REJECTED | 422 | 计算器沙箱拒执行 |
| CONFLICT_DETECTED | 409 | 规则冲突 |

**Auth**：`Authorization: Bearer <token>`。MVP 单 hardcoded token（`.env` 中 `API_TOKEN=xxx`）。

**Pagination**：`?page=1&page_size=20`（默认 20，最大 100）。

---

## §6 前端设计

### 6.1 页面路由表

| 路由 | 页面组件 | 用途 | Auth | V0.1 |
|------|---------|------|:---:|:---:|
| / | LoginPage | 登录 / 演示模式入口 | No | ✅ |
| /dashboard | DashboardPage | 对话主页 | Yes | ✅ |
| /report/[thread_id] | ReportPage | 决策报告详情 | Yes | ✅ |
| /knowledge | KnowledgePage | 企业本体浏览 | Yes | ✅ |
| /review | ReviewWorkbench | 候选审核工作台 | Yes | ✅ |
| /settings | SettingsPage | 企业信息/设置 | Yes | ✅ |
| /contract | ContractPage | 合同风险扫描 | Yes | ❌ V0.2 |
| /policy | PolicyPage | 政策追踪 | Yes | ❌ V0.2 |

### 6.2 组件树

```
App (layout.tsx)
├── AuthGuard (检查 token，缺失 → /)
├── Layout
│   ├── Sidebar
│   │   ├── LogoAndBrand (源策 YCA)
│   │   ├── ThreadList (对话线程，时间倒序)
│   │   │   └── ThreadItem (标题/预览/时间/高亮)
│   │   ├── NewChatButton
│   │   ├── NavLinks (Dashboard/Knowledge/Review/Settings)
│   │   └── UserSection (头像/名称/退出)
│   └── TopBar (移动端切换 + 页面标题)
│
├── DashboardPage (/dashboard)
│   ├── ChatView
│   │   ├── EmptyState (欢迎 + 6 个示例问题卡片 2×3 网格)
│   │   ├── MessageList
│   │   │   ├── UserMessage (气泡，右对齐)
│   │   │   │   └── AttachedFiles (上传文件列表)
│   │   │   └── AgentMessage (气泡，左对齐)
│   │   │       ├── ThinkingIndicator (处理中动画)
│   │   │       ├── DecisionCard ★ 核心组件
│   │   │       │   ├── ConclusionBadge (红🔴/黄🟡/绿🟢)
│   │   │       │   ├── CalculationTable (S3 计算场景)
│   │   │       │   ├── EvidenceChain (可展开：结论→规则→定理→公理→法规原文)
│   │   │       │   ├── RiskLabel (风险等级标签)
│   │   │       │   ├── UncertaintyBlock (不确定项，含影响)
│   │   │       │   ├── ActionList (建议操作，含类型/时限/权限)
│   │   │       │   └── ActionBar (👍 👎 📋复制 📤导出)
│   │   │       └── ErrorMessage (失败提示 + 重试按钮)
│   │   └── ChatInput
│   │       ├── MessageTextarea (自适应高度，Enter 发送)
│   │       ├── FileUploadButton (📎，拖拽上传区)
│   │       └── SendButton (空/加载中禁用)
│   └── LoadingSkeleton (初始加载 3 行骨架屏)
│
├── ReportPage (/report/[thread_id])
│   ├── ReportHeader (标题/时间/场景标签)
│   ├── DecisionCard (全宽，结构同对话版)
│   ├── EvidenceTimeline (推理步骤时间线)
│   ├── UncertaintySection (全部不确定项 + 解决状态)
│   ├── ActionPlan (按类型分组：申报调整/补缴退税/备案留档/通知提醒)
│   └── ExportBar (📄 PDF导出 / 🔗 分享链接)
│
├── KnowledgePage (/knowledge)
│   ├── EnterpriseProfile (纳税人身份/行业/规模/地区，可编辑)
│   ├── UploadedDocuments (已上传文档 + 提取状态)
│   ├── ExtractedConcepts (表格：名称/类型/域/置信度/状态)
│   └── OntologyCanvas (React Flow，V0.1 只读)
│       ├── NodeComponent (按 entity_type 着色)
│       ├── EdgeComponent (按 edge_type 标注)
│       └── DetailPanel (节点点击：属性/关系/知识块)
│
├── ReviewWorkbench (/review) ★ 审核工作台
│   ├── BatchSelector (提取批次下拉)
│   ├── ProgressBar (27/45 候选已审核)
│   ├── CandidatePanel (分栏布局)
│   │   ├── SourcePanel (左) — 原文高亮
│   │   └── ExtractionPanel (右) — 提取结果/类型/定义/置信度/校验状态
│   ├── ConflictPanel (pending_arbitration 时显示 — Model A vs B 并排)
│   ├── ActionButtons (✓ 确认 | ✎ 修改 | ✗ 拒绝 | ↩ 合并 | ⏭ 跳过)
│   ├── BatchActions (同类型全部确认 | 同错误全部修正 | 导出待办 JSON)
│   └── KeyboardHints (Y=确认 N=拒绝 E=修改 M=合并 Space=跳过 Enter=下一个)
│
├── SettingsPage (/settings)
│   ├── EnterpriseForm (企业信息编辑)
│   ├── TeamSection (成员列表, V0.2+)
│   └── UsageSection (使用量统计, V0.2+)
│
└── Shared Components
    ├── LoadingSpinner (旋转动画)
    ├── LoadingSkeleton (脉冲占位块)
    ├── EmptyState (图标 + 消息 + CTA 按钮)
    ├── ErrorState (错误消息 + 重试按钮)
    └── Pagination (分页导航)
```

### 6.3 交互流程图

```
FLOW 1: 主决策流
─────────────────
Login → Dashboard (EmptyState + 6 示例问题)
  → 点击示例 / 输入问题 → Send
  → MessageList: UserMessage 即时显示
  → MessageList: ThinkingIndicator (骨架脉冲, 0.5-3s)
  → MessageList: AgentMessage + DecisionCard
    → 读结论徽章 (红/黄/绿)
    → 展开 EvidenceChain 验证依据
    → 检查不确定项
    → 点击 Action 看操作步骤
    → 👍 认可 / 👎 纠正
  → 继续追问 或 NewChat

FLOW 2: 候选审核流
──────────────────
Knowledge Page → "审核候选" → /review
  → 选择批次 BatchSelector
  → 首条候选加载 (左侧原文，右侧提取)
  → 审核: 检查名称/类型/定义/置信度
    → 正确 → Y 键 / ✓ → 下一条
    → 需改 → E 键 / ✎ → 编辑 → 确认 → 下一条
    → 错误 → N 键 / ✗ → 下一条
    → 重复 → M 键 / ↩ → 选合并目标 → 合并
    → 不确定 → Space / ⏭ → 跳过
  → ProgressBar 更新
  → 批次完成 → "审核完成" + 统计

FLOW 3: 知识探索流
──────────────────
Knowledge Page → OntologyCanvas (React Flow)
  → 图谱加载 (按类型着色节点 + 标注边)
  → 点击节点 → DetailPanel 滑入
    → 查看: entity_type/label/definition/legal_ref (axiom)
    → 查看: derived params (theorem)
    → 查看: 关联边 + knowledge_blocks
  → 滚轮缩放/拖拽/固定节点
  → V0.1 只读

FLOW 4: 容错流
──────────────
任何 API 调用失败:
  → ErrorMessage 显示
  → "回答生成失败，请重试" / "连接超时"
  → 重试按钮 → 重发最后一条消息
  → 持续失败 → "服务暂时不可用，请稍后再试"
```

### 6.4 页面状态矩阵

| 页面 | Loading | Empty | Data | Error |
|------|---------|-------|------|-------|
| Login | — | 登录表单 + 演示入口 | — | "连接服务器失败" + 重试 |
| Dashboard (无对话) | — | Welcome + 6 示例问题 2×3 网格 | — | — |
| Dashboard (有对话) | 3 行骨架屏脉冲 | — | Sidebar + MessageList + ChatInput | "加载对话失败" + 重试 |
| Dashboard (回答中) | — | — | UserMessage + ThinkingIndicator → DecisionCard | "回答生成失败" + 重试 |
| Report | 全页骨架屏 | "未找到该报告" + 返回按钮 | 完整报告 + 导出按钮 | "报告加载失败" + 重试 |
| Knowledge | 图谱骨架屏 (节点动画) | "请先上传企业文档或填写企业信息" | React Flow 画布 + 企业画像 | "本体加载失败" + 重试 |
| Review Workbench | 批次列表骨架屏 | "没有待审核的候选" + 返回 | 分栏审核 UI | "加载失败" + 重试 |
| Review (全审完) | — | "本批次已全部审核完成" + 统计 | — | — |
| Settings | 表单骨架屏 | — | 企业信息表单 | "保存失败" + 重试 |

---

## §7 前后端契约

### 7.1 核心契约：POST /api/ask

```
Request:
  POST /api/ask
  Headers: Authorization: Bearer <token>
  Body: {
    "question": "公司买了一批办公电脑，开的专票，能抵扣进项吗？",
    "thread_id": "thread_xxx" | null,
    "enterprise_id": "ent_xxx",
    "attachments": ["file_id_1"] | null
  }

Response (200):
{
  "status": "ok",
  "data": {
    "thread_id": "thread_xxx",
    "message_id": "msg_xxx",
    "intent": {
      "domain": "增值税",
      "scenario": "进项税额抵扣",
      "strategy": "S2",
      "entities": ["办公电脑", "增值税专用发票"],
      "missing_info": ["采购用途", "是否已认证"]
    },
    "decision_card": {
      "conclusion": "可以抵扣",
      "badge": "green",
      "confidence": 82,
      "calculation": null,
      "evidence_chain": [
        {"level": "conclusion", "text": "办公电脑属于生产经营用固定资产..."},
        {"level": "rule", "text": "进项税抵扣三条件：①一般纳税人 ②合法扣税凭证 ③用于应税项目", "rule_id": "THEOREM_A1"},
        {"level": "axiom", "text": "《增值税法》进项税额抵扣基本规定", "axiom_id": "AXIOM_A1", "legal_ref": "增值税法第X条"},
        {"level": "regulation", "text": "（法规原文引用）", "regulation_id": "REG_xxx"}
      ],
      "risk_labels": [{"level": "green", "text": "判断明确，风险低"}],
      "uncertainties": [
        {"question": "专票是否已认证？", "impact": "若未认证，需在开票之日起360天内完成认证", "severity": "low"},
        {"question": "是否部分用于免税/简易计税项目？", "impact": "若混用，需按比例转出进项", "severity": "medium"}
      ],
      "actions": [
        {"type": "notification", "title": "认证提醒", "steps": ["确认专票已在360天内认证"], "deadline": "开票之日起360天内", "authority": "accountant_confirm"}
      ],
      "generated_at": "2026-07-15T10:30:00Z"
    }
  }
}
```

### 7.2 Auth 契约

- 所有 `/api/*` 端点需 `Authorization: Bearer <token>`
- MVP 单 token：`.env` 中 `API_TOKEN=xxx`
- 前端登录（演示模式：自动生成 token）存 localStorage key `access_token`
  - **注意**：localStorage 为 MVP 演示简化方案，V1.0 改为 httpOnly Cookie + CSRF Token（安全加固见审查要点 Step 7 Never Do）
- LLM API Key（Kimi/DeepSeek/Qwen3）走 macOS Keychain，`config.py` 通过 `source ~/WorkBuddy/scripts/load-env.sh` 加载
- 401 响应：`{"status": "error", "error": {"code": "UNAUTHORIZED", "message": "Invalid or expired token"}}`

### 7.3 前端通信规范

- Base URL：`NEXT_PUBLIC_API_URL=http://localhost:8070`
- 所有 API 调用经 `frontend/src/lib/api.ts`（单点 fetch 逻辑）
- API 客户端处理：Auth header 注入、JSON 解析、错误转换、504 重试 1 次
- MVP 无需 SSE — 请求-响应即可

### 7.4 分页契约

```
Request:  ?page=1&page_size=20
Response: { "status": "ok", "data": [...], "meta": {"page": 1, "page_size": 20, "total": 100, "total_pages": 5} }
```

---

## §8 视觉原型规范

### 8.1 Design Tokens（Tailwind 配置）

```
Colors:
  primary:      #2563EB (Blue 600)  — 品牌色、按钮、链接
  primary-light:#DBEAFE (Blue 100)  — hover 背景
  success:      #16A34A (Green 600) — 🟢 结论徽章、通过
  warning:      #F59E0B (Amber 500) — 🟡 结论徽章、待审核
  danger:       #DC2626 (Red 600)   — 🔴 结论徽章、拒绝、风险
  neutral:      Slate 50-900        — 背景、边框、文本

Typography:
  font-sans: 'Inter' (Latin) + 'Noto Sans SC' (Chinese)
  font-mono: 'JetBrains Mono' (代码、数字、ID)
  Scale: 2xl(24px)/xl(20px)/lg(18px)/base(16px)/sm(14px)/xs(12px)

Spacing:   4px base (1=4px, 2=8px, 3=12px, 4=16px, 6=24px, 8=32px, 12=48px)
Radius:    sm(4px)/md(6px)/lg(8px)/xl(12px)/2xl(16px)
Shadow:    sm(1px 2px 4px)/md(2px 4px 8px)/lg(4px 8px 16px)
```

### 8.2 视觉原型

完整视觉原型 HTML 输出至独立文件：`docs/v1_源策财税MVP/前端视觉原型_ontology_V1.0.html`

展示 6 个关键界面：
1. 登录页 — 源策 YCA 品牌卡片 + "进入演示模式" 按钮 + hover 动效
2. Dashboard 空态 — 侧边栏 + 欢迎消息 + 6 示例问题 2×3 网格
3. Dashboard 对话中 — Sidebar 线程列表 + UserMessage + DecisionCard（🟢 结论）
4. DecisionCard 详情 — ConclusionBadge + CalculationTable + EvidenceChain（可折叠）+ RiskLabel + UncertaintyBlock + ActionList + ActionBar
5. 审核工作台 — 分栏（左原文高亮 / 右提取结果）+ 操作按钮 + 进度条 + 键盘提示
6. 知识图谱页 — 企业画像表单 + React Flow 示意画布

---

## §9 部署架构

### 9.1 Docker Compose

```yaml
services:
  backend:
    build:
      context: ..
      dockerfile: deploy/Dockerfile.backend
    ports:
      - "8070:8070"
    environment:
      - BACKEND_PORT=8070
      - DB_PATH=/data/oo.db
      - CHROMA_PATH=/data/chroma
      - YAML_SCHEMA_PATH=/app/data/schemas
    volumes:
      - ./data:/data
    restart: unless-stopped

  frontend:
    build:
      context: ../frontend
      dockerfile: ../deploy/Dockerfile.frontend
    ports:
      - "3070:3070"
    environment:
      - NEXT_PUBLIC_API_URL=http://backend:8070
    depends_on:
      - backend
    restart: unless-stopped

  nginx:
    image: nginx:alpine
    ports:
      - "8150:80"
    volumes:
      - ./nginx.conf:/etc/nginx/conf.d/default.conf
    depends_on:
      - frontend
      - backend
    restart: unless-stopped
```

**与当前 docker-compose.yml 的差异**：移除 PostgreSQL（MVP 用 SQLite 嵌入式）、移除 Redis（无缓存依赖）、端口修正为 8070/3070/8150。

### 9.2 Dockerfiles

**Dockerfile.backend**：
```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app/ ./app/
COPY data/ ./data/
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8070"]
```

**Dockerfile.frontend**：
```dockerfile
FROM node:20-alpine
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build
CMD ["npm", "start", "--", "-p", "3070"]
```

### 9.3 数据卷

| 挂载路径 | 内容 | 持久化 |
|---------|------|:---:|
| `./data/oo.db` | SQLite 主库 | ✅ |
| `./data/chroma/` | ChromaDB 向量嵌入 | ✅ |
| `./data/schemas/` | TBox YAML Schema | Git 版本管理 |
| `./data/enterprises/` | 按企业 SQLite 文件 | ✅ |

---

## §10 MVP 实施路径

### 10.1 实施顺序（4 Phase）

```
Phase A: Foundation（必须先做，所有功能的基础）
────────────────────────────────────────────────
A1. 后端骨架
    - FastAPI app + lifespan + CORS + config
    - SQLite 连接管理 + FTS5 建表
    - ChromaDB 客户端初始化
    - YAML Schema 加载器
    - /health + /status 端点
    - Dockerfile.backend
    → 依赖：无

A2. 前端骨架
    - 修复 Next.js 模板：{项目名称} → 源策 YCA
    - 安装 shadcn/ui + 配置 Tailwind theme
    - Layout（Sidebar + TopBar）
    - Login 页（演示模式 + hardcoded token）
    - Dashboard 页壳 + EmptyState
    - 端口修正：8000 → 8070
    - Dockerfile.frontend
    → 依赖：无

A3. 数据模型 + 种子数据
    - 全部 SQLAlchemy 模型（表 1-18）
    - 建表迁移脚本
    - 种子数据：15 axiom + 18 theorem（6 MVP 场景覆盖）
    → 依赖：A1

Phase B: 构建时链路（知识生产）
────────────────────────────────────────────────
B1. 采集服务 (collection.py)
    - DocumentParser（C1: PDF/Word/MD/HTML/Excel）
    - DualModelExtractor（C2+C2a: Kimi+DeepSeek）
    - StructuredImporter（C3: CSV/Excel）
    → 依赖：A1, A3

B2. 梳理服务 (organization.py)
    - Deduplicator（O1: MD5 + O2: ChromaDB）
    - Disambiguator（O2a: 4-factor score）
    - Classifier（O3: LLM domain→cluster→block）
    - HierarchyInferrer（O4: is_a 推理）
    → 依赖：B1

B3. 建设服务 (building.py)
    - TierClassifier（B1a: axiom/theorem/corollary）
    - NodeCreator（B1: candidate → kg_nodes）
    - EdgeCreator（B2: relation → kg_edges）
    - SchemaValidator（B4: YAML startup check）
    → 依赖：B2

B4. 暂存服务 (staging.py)
    - StagingGate（B1b: batch + V1-V4 + publish/rollback）
    → 依赖：B3

B5. 审核工作台前端 (/review)
    - 分栏布局：源文 + 提取结果
    - 操作按钮 + 键盘快捷键（Y/N/E/M/Space/Enter）
    - 批量操作
    - API 对接 /api/organize/*
    → 依赖：B1, A2

Phase C: 运行时链路（知识消费）
────────────────────────────────────────────────
C1. 推理服务 (reasoning.py)
    - CalculatorSandbox（D1a: AST + 100ms timeout）
    - RuleMatcher（R3: Rete-lite IF-THEN）
    - KGTraverser（R4: BFS 2-hop）
    - ConstraintValidator（R1: consistency）
    - ConflictDetector（R5: L1+L2）
    - RippleScanner + RippleValidator（R11: 涟漪效应）
    - GoldenSetRunner + AnswerComparator（R13: Golden Set 回归）
    → 依赖：B3

C2. 决策服务 (deciding.py)
    - IntentParser（D1: I1-I4 四级路由）
    - StrategySelector（D1: S1-S8）
    - KnowledgeRetriever（D1: parallel multi-memory）
    - CoverageChecker（D1: ≥90%/60-90%/<60%）
    - LLMSynthesizer（D1: constrained synthesis）
    - DecisionCardBuilder（D2: structured JSON）
    - FeedbackProcessor（D4: 👍/👎）
    → 依赖：C1

C3. 对话前端 (Dashboard + Report)
    - ChatInput（textarea + file upload）
    - MessageList（UserMessage + AgentMessage）
    - DecisionCard（组件树中标注 ★ 的核心组件）
    - Loading/Empty/Error 全四态
    - 线程管理（CRUD + 切换）
    → 依赖：C2, A2

Phase D: 集成与打磨
────────────────────────────────────────────────
D1. 企业管理
    - Enterprise API + Settings CRUD
    - 按企业数据隔离
    → 依赖：A3

D2. 知识浏览前端 (/knowledge)
    - EnterpriseProfile + ExtractedConcepts
    - OntologyCanvas（React Flow 只读）
    - 知识搜索
    → 依赖：A2

D3. 检索服务 (search.py)
    - ChromaDB + FTS5 统一检索
    → 依赖：A1

D4. Docker Compose + nginx
    - 重写 docker-compose.yml（移除 PG/Redis）
    - 创建 nginx.conf
    - 端到端部署验证
    → 依赖：A1, A2

D5. 端到端验收（C6）
    - 上传 5 份模拟文档
    - 走通全链路：C1→C2→O1→O2→O2a→O0→B1→B1a→B1b→S1
    - 1 个工作日 → 可 /ask 查询
```

### 10.2 风险表

| 风险 | 影响 | 概率 | 缓解 |
|------|------|:---:|------|
| LLM 提取 F1 过低 | 高 | 中 | C2a 双模型仲裁降低幻觉；O0 人工审核兜底 |
| 双模型成本过高 | 中 | 低 | 先单模型跑通，双模型仅对关键域启用 |
| 知识库稀疏不足支撑 6 场景 | 高 | 低 | tax-coach-eval B 域 100+ 公理已验证，15+18 种子够用 |
| 计算器沙箱绕过 | 高 | 低 | AST 白名单已充分验证，无文件/网络/import 权限 |
| 暂存门禁过严阻止有效知识 | 中 | 中 | V1-V4 阈值可调，V4 仅告警不阻断 |
| React Flow 大图性能 | 低 | 低 | MVP ~33 节点，React Flow 轻松承载 1000+ 节点 |
| Schema 变更需迁移 | 中 | 低 | SQLite 追加式 Schema，暂存门禁防坏写 |
| 单人开发瓶颈 | 高 | 高 | 严守 MVP 范围；复用 tax-coach-eval 代码；自动化测试 |

---

> 本文档为 Step 2 架构定楼层交付物。Step 3（规则约束层）将以本文档为输入，初始化目录骨架、编码规范、统一管理清单。

---

## V1.1 架构确认

> 日期：2026-07-17 | 结论：V1.0 架构设计方案完整覆盖 V1.1 全部变更，无需修改架构文档。

**覆盖确认**：

| V1.1 变更 | 架构覆盖位置 | 状态 |
|-----------|------------|:--:|
| Actions Service（`app/services/actions.py`） | §4.1 目录结构 | ✅ |
| Actions API（6 REST 端点） | §6 API 设计 | ✅ |
| Actions 种子数据（15 条） | §4.6 表15 actions | ✅ |
| 前端 Actions 页面 | §7.1 组件树 ActionList/ActionPlan/ActionBar | ✅ |
| Schema 修复（credibility 列） | §4.2 knowledge_blocks | ✅ |
| TBox/Graph 种子数据 | §4.6 kg_nodes/kg_edges | ✅ |
| ABox 管线端到端 | §5 OAG Pipeline | ✅ |

**结论**：V1.1 是 V1.0 架构设计中已定义但未实现的组件落地，不涉及架构变更。

---

## V1.1.1 原型变更 — DecisionCard ActionList 连线 Actions 表

> 日期：2026-07-17 | 变更类型：原型增补 + 后端连线
> 背景：actions 表已有 15 条结构化行动数据，但 `/api/ask` 决策接口未查询 actions 表，DecisionCard 的 ActionList 仍展示简化版文字建议。

### 设计目标

决策引擎输出结论后，自动按 `trigger_rule_id` 查询关联 Action，将结构化操作指引（含步骤/材料/时限/前置条件）嵌入 DecisionCard，替代当前的简化版文字建议。

### 数据流

```
/api/ask 请求
  → 推理引擎：规则匹配 → 确定 trigger_rule_id
  → ActionService.get_actions_for_rule(rule_id) → 查询 actions 表
  → 返回结构化 Action 列表（steps + evidence_required + preconditions + deadline + authority）
  → DecisionCard JSON 中嵌入选中的 actions
  → 前端 DecisionCard 组件渲染富 Action 卡片
```

### 前后端契约

**DecisionCard JSON 中新增/变更字段**：

```json
{
  "actions": [
    {
      "id": 1,
      "action_type": "declaration_adjustment",
      "steps": [
        {"step_number": 1, "description": "计算扣除限额", "auto_or_manual": "auto"},
        {"step_number": 2, "description": "填报A105000表第15行", "auto_or_manual": "manual"}
      ],
      "deadline": "次年5月31日前",
      "authority": "accountant_confirm",
      "evidence_required": [
        {"document_type": "招待费明细账", "description": "按日期/客户/事由/金额列示"},
        {"document_type": "发票复印件", "description": "每笔招待费的对应发票"}
      ],
      "preconditions": [
        {"condition": "费用类型为业务招待费", "required": true},
        {"condition": "实际发生额超出扣除限额", "required": true}
      ]
    }
  ]
}
```

**变更说明**：
- `actions` 字段之前是简化版 `ActionItem[]`（type/title/description/deadline/authority），只展示一行文字
- 现在改为从 actions 表查询的完整结构，包含编号步骤（标注自动/人工）、所需材料清单、前置条件
- 字段 `action_type` 使用 6 种类型（与 actions 表一致），替代旧的 4 种简化类型

### 组件树变更（DecisionCard 子树）

```
DecisionCard
├── ConclusionBadge (不变)
├── EvidenceChain (不变)
├── CalculationTable (不变)
├── ActionList ★ 增强
│   └── ActionCard (每条 Action 一张卡片)
│       ├── ActionTypeBadge (6色徽章：申报调整/补缴退税/...)
│       ├── StepsList (编号步骤，每步标注 🤖自动/✋人工)
│       ├── EvidenceList (所需材料，📎 图标)
│       ├── PreconditionBar (前置条件，⚠️ 图标)
│       └── MetaBar (⏰ 时限 + 👤 权限)
├── RiskLabel (不变)
├── UncertaintyBlock (不变)
├── Suggestion (不变)
└── ActionBar (👍👎📋📤，不变)
```

### 涉及文件

| 文件 | 操作 | 说明 |
|------|------|------|
| `app/services/deciding.py` | 修改 | DecisionCardBuilder 中新增 `_enrich_actions()` — 按 matched_rule_ids 查 actions 表 |
| `frontend/src/components/chat/DecisionCard.tsx` | 修改 | ActionItem 类型更新 + ActionList 渲染升级为富 Action 卡片 |
| `frontend/src/types/api.ts` | 修改 | 新增 DecisionCardAction 类型（或复用 Action 类型） |

### 视觉原型同步

> 需同步更新 `docs/v1_源策财税MVP/前端视觉原型_ontology_V1.0.html` 中 DecisionCard 的 ActionList 区域：
> - 将当前的简化版（一行文字+时限）替换为富 Action 卡片
> - 展示步骤编号 + 自动/人工标签 + 所需材料清单 + 前置条件
> - 6 种 action_type 用 6 种颜色区分
> - [ ] 待实施后同步
