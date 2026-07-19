# 审核报告：Step 2 — 架构定楼层

> 审查日期：2026-07-16 | 审查轮次：第 1 轮 | 审查视角：系统架构师
> 审查模式：标准审查（文档审查）
> 审查对象：`docs/v1_源策财税MVP/技术架构设计方案_ontology_V1.0.md`（10 章 ~1400 行）
> 上游依据：`结构化需求文档_ontology_V1.0.md`（30 REQ）+ `整体方案_ontology_V3.0.md`（14 章）+ `CLAUDE.md` 目录红线
> 审查重点：**整体方案与需求是否得到充分、全面的设计**（用户特别要求）

---

## 一、修复确认

> 本轮为 Step 2 首轮审查。Step 1 第 1 轮的 3 个 P1 已确认全部修复（架构基于修复后需求编写）。

| # | Step 1 遗留问题 | 级别 | 修复状态 | 证据 |
|---|---------|------|---------|------|
| P1-1 | 需求来源引用 V3.1（实际 V3.0） | P1 | ✅ 已修复 | 需求第4行已改为 `整体方案_ontology_V3.0.md` |
| P1-2 | REQ-C2 关系类型 7种(含is_a,缺derives_from) | P1 | ✅ 已修复 | 需求第103行改为「8种核心边，与§4.3一致」，第104行明确 is_a 属 TBox 层级 |
| P1-3 | 实体消歧决策17未落地 | P1 | ✅ 已修复 | 需求新增 REQ-O2a（加权评分 0.45+0.2+0.2+0.15，阈值0.85/0.60），架构 organization.py Disambiguator 落地 |

**修复率**：3/3 = 100%。需求质量达标后进入架构设计，输入基准正确。

---

## 二、验证详情

> 本轮 P0 = 0，无 P0 需逐项展开。以下对核心 P1 展开说明。

### P1-1　认证 Token 存 localStorage，违反安全红线

**位置**：§7.2 Auth 契约，第 1111 行
```
- 前端登录（演示模式：自动生成 token）存 localStorage key `access_token`
```

**影响**：审查要点 Step 7「Never Do」明确要求「Token 未存 localStorage — 认证令牌不走客户端可访问存储」。localStorage 可被 XSS 攻击读取，是认证令牌存储的已知反模式。虽 Step 7 才做安全加固，但架构设计阶段已埋下隐患——前端 §6.2 组件树中 AuthGuard（第912行）从 localStorage 读 token 验证，若 Step 3 规范层不纠正，Step 5 编码将直接按架构实现此模式。

**修复建议**：架构 §7.2 注明「MVP 演示模式暂用 localStorage，V1.0 改为 httpOnly Cookie + CSRF Token」，并在 §6.2 AuthGuard 注释中标注此临时性。或 MVP 即采用 httpOnly Cookie。

**工作量**：5 分钟（文档修订）

---

## 三、交叉审核（架构 vs 需求 REQ 追踪 + 整体方案能力映射）

> Step 2 专项：逐条追踪需求 30 个在研 REQ 到架构的 Service / API / 数据模型三层，验证"充分、全面的设计"。

### 3.1 R编号追踪矩阵（需求 → 架构）

| REQ | 优先级 | Service 模块 | API 端点 | 数据模型表 | 覆盖？ |
|-----|:------:|------------|---------|----------|:------:|
| C1 | P0 | collection.py DocumentParser | POST /api/collect/documents | raw_materials | ✅ |
| C2 | P0 | collection.py DualModelExtractor | POST /api/collect/extract/{id} | candidates | ✅ |
| C2a | P0 | dual_model.py | POST /api/collect/extract-batch | candidates(model_a/b/consensus) | ✅ |
| C2b | P1 | (few_shots API) | CRUD /api/collect/few-shots | few_shot_examples | ✅ |
| C3 | P0 | collection.py StructuredImporter | POST /api/collect/import/structured | structured_data | ✅ |
| C6 | P1 | (端到端验收) | — (验收标准类) | — | ⚠️ P2 |
| O0 | P0 | organization.py ReviewManager | GET/POST /api/organize/candidates/* | candidates+review_events | ✅ |
| O1 | P0 | organization.py Deduplicator | POST /api/organize/dedup/run | candidates | ✅ |
| O2 | P0 | organization.py Deduplicator | POST /api/organize/dedup/run | candidates | ✅ |
| O2a | P0 | organization.py Disambiguator | POST /api/organize/disambiguate | candidates | ✅ |
| O3 | P0 | organization.py Classifier | POST /api/organize/classify/{id} | candidates | ✅ |
| O4 | P0 | organization.py HierarchyInferrer | POST /api/organize/hierarchy/infer | kg_edges | ✅ |
| B1 | P0 | building.py NodeCreator | POST /api/build/nodes | kg_nodes | ✅ |
| B1a | P0 | building.py TierClassifier | POST /api/build/layer-judgment/{id} | kg_nodes(node_type) | ✅ |
| B1b | P0 | staging.py StagingGate | POST /api/build/staging/* | staging_facts | ✅ |
| B2 | P0 | building.py EdgeCreator | POST /api/build/edges | kg_edges | ✅ |
| B4 | P0 | schema_validator.py | POST /api/build/schema/validate | (YAML Schema) | ✅ |
| S1 | P0 | common/database.py + models | (基础设施) | 全部表 | ✅ |
| S2 | P0 | (data_isolation_key + db_path) | (基础设施) | enterprises+tenants | ✅ |
| S3 | P0 | yaml_loader.py + models | (基础设施) | TBox YAML / ABox SQLite | ✅ |
| S4 | P1 | evidence_id + lineage API | GET /api/knowledge/lineage/{id} | kg_nodes/edges.evidence_id | ✅ |
| R1 | P0 | reasoning.py ConstraintValidator | POST /api/reason/validate | kg_nodes/edges | ✅ |
| R2 | P0 | reasoning.py (注释缺,API有) | POST /api/reason/classify | kg_edges(is_a) | ⚠️ P2 |
| R3 | P0 | reasoning.py RuleMatcher | POST /api/reason/match-rules | kg_rules | ✅ |
| R4 | P0 | reasoning.py KGTraverser | POST /api/reason/traverse | kg_nodes/edges | ✅ |
| R5 | P0 | conflict_detector.py | POST /api/reason/detect-conflicts | kg_rule_conflicts | ✅ |
| D1 | P0 | deciding.py (IntentParser等5组件) | POST /api/ask | (运行时) | ✅ |
| D2 | P0 | deciding.py DecisionCardBuilder | POST /api/ask | (运行时) | ✅ |
| D1a | P0 | calculator.py | POST /api/ask/calculate | (运行时) | ✅ |
| D4 | P1 | feedback.py | POST /api/ask/feedback/{id} | episodic_memory | ✅ |

**R编号覆盖率**：28/30 完整覆盖 + 2 个 ⚠️（C6 验收类无独立API、R2 注释遗漏）= **100% 有架构对应**

### 3.2 逆追踪（架构有但需求未定义 — 镀金/分解不足检测）

| 架构模块 | 编号 | 需求定义？ | 上游依据 | 判定 |
|---------|------|:--------:|---------|------|
| ripple.py + API + (无独立表) | R11 涟漪扫描 | ❌ 无 REQ-R11 | 整体方案 §4.8 涟漪机制 | P2 需求分解不足 |
| golden_set_validator.py + API + 表19-20 | R13 Golden Set | ❌ 无 REQ-R13 | NF-R1「Golden Set回归」+ 整体方案§1.5 | P2 需求分解不足 |
| extraction_metrics 表18 | 质量仪表盘 | ❌ 无对应REQ | C2a 双模型质量监控合理增强 | P2 合理增强 |

> R11/R13 不是纯镀金——整体方案 §4.8 和 NF-R1 有依据，但需求文档未将其分解为功能需求项。架构超前设计了需求未展开的能力。建议需求补 REQ-R11/REQ-R13，或在架构注明来源。

### 3.3 关键设计决策落地核对（架构 vs 整体方案 §11）

| 决策# | 决策 | 架构落地 | 状态 |
|-------|------|---------|:----:|
| 5 | TBox/ABox分离 | yaml_loader.py(TBox) + SQLite(ABox) | ✅ |
| 8 | 推论不入KG | kg_nodes CHECK(node_type IN axiom/theorem) | ✅ |
| 9 | 三引擎存储 | SQLite+FTS5 + ChromaDB + YAML | ✅ |
| 14 | 知识发布三层+门禁 | staging_facts表 + StagingGate(V1-V4) | ✅ |
| 15 | 事实溯源evidence_id | kg_nodes/edges.evidence_id NOT NULL | ✅ |
| 16 | 风险分层发布 | staging_facts.risk_tier(low/medium/high/sensitive) | ✅ |
| 17 | 实体消歧加权评分 | Disambiguator: 0.45+0.2+0.2+0.15, 阈值0.85/0.60 | ✅ |
| 18 | 增量回滚 | staging_facts.rollback_group + pre/post_hash | ✅ |

**决策落地率**：8/8 = 100%（核对的 8 条知识治理决策全部落地）

### 3.4 前端路由表一致性（架构 §6.1 vs 需求 §3.1）

| 需求路由 | 需求定义 | 架构路由 | 架构定义 | 一致？ |
|---------|---------|---------|---------|:------:|
| / | 对话首页 P0 | / | LoginPage（登录入口） | ⚠️ 路由语义变了 |
| — | — | /dashboard | 对话主页 | ⚠️ 新增（合理改进） |
| /report/{id} | 决策报告 P0 | /report/[thread_id] | 决策报告 | ✅ |
| /knowledge | 企业本体 P1 | /knowledge | 企业本体浏览 | ✅ |
| /settings | 设置 P1 | /settings | 企业信息/设置 | ✅ |
| — | — | /review | 候选审核工作台 | ⚠️ 新增(REQ-O0需要,需求路由表遗漏) |
| /contract | 合同扫描 P1 | /contract | ❌ V0.2 | ⚠️ 优先级不一致 |
| /policy | 政策追踪 P1 | /policy | ❌ V0.2 | ⚠️ 优先级不一致 |

---

## 四、新增问题清单

### P0（阻塞）

| # | 问题 | 位置 | 影响 | 修复建议 | 工作量 |
|---|------|------|------|---------|--------|
| — | 无 | — | — | — | — |

**P0 = 0**

### P1（重要）

| # | 问题 | 位置 | 影响 | 修复建议 | 工作量 |
|---|------|------|------|---------|--------|
| P1-1 | 认证 Token 存 localStorage，违反安全红线（Never Do「Token未存localStorage」） | §7.2 第1111行 + §6.2 AuthGuard | XSS 可读取 token；Step 5 编码将直接按架构实现此反模式 | 注明「MVP暂用,V1.0改httpOnly Cookie」或 MVP 即采用 httpOnly Cookie | 5分钟 |

### P2（改善）

| # | 问题 | 位置 | 修复建议 |
|---|------|------|---------|
| P2-1 | R11(涟漪)/R13(Golden Set) 需求分解不足：架构有完整 Service+API+表19-20，但需求无 REQ-R11/R13 | §5.2 ripple.py/golden_set_validator.py | 需求补 REQ-R11/REQ-R13，或架构注明来源(NF-R1/§4.8) |
| P2-2 | 前端路由表与需求§3.1不一致：需求 / = 对话首页，架构 / = LoginPage + /dashboard = 对话主页 | §6.1 vs 需求§3.1 | 架构新增登录页是合理改进，但需求路由表应同步更新 |
| P2-3 | 架构新增 /review 路由（审核工作台），需求§3.1路由表未列 | §6.1 | 需求§3.1 补充 /review 路由（REQ-O0 的界面落地） |
| P2-4 | /contract+/policy 优先级不一致：需求标P1(部分纳入)，架构标V0.2(不做) | §6.1 vs 需求§3.1 | 明确 V0.1 是否纳入：若不做则需求降为 P2；若部分做则架构补设计 |
| P2-5 | reasoning.py Service 注释写「R1/R3/R4」缺 R2，但 API 有 POST /api/reason/classify(R2) | §5.2 第725行 | 注释补 R2 |
| P2-6 | LLM API Key 存储方式架构未明确：需求 NF-S1 要求走 Keychain，架构 §7.2 只说了 YCA token 存 .env | §7.2 + config.py | 架构补注 LLM API Key 走 macOS Keychain（config.py 加载） |
| P2-7 | C6 端到端验收无独立 API/Service | §5.2-5.3 | C6 是验收标准类需求，建议在 §10 MVP实施路径 Phase 4 体现端到端验收步骤 |

---

## 五、质量评估

**总体评价**：

架构文档质量优秀，是本项目迄今最扎实的交付物。10 章结构完整，完全符合 Step 2 要求（目录结构/技术选型/系统架构/后端设计/前端设计/前后端契约/部署架构/MVP路径），前端原型 5 份交付物齐全（路由表/组件树/交互流程图/状态矩阵/视觉原型HTML）。

**"充分、全面的设计"验证**：
- **需求覆盖充分**：30 个在研 REQ 100% 有架构对应（Service+API+数据模型三层映射），R编号追踪无遗漏
- **整体方案落地全面**：8 条知识治理关键决策 100% 落地（暂存/证据/分层发布/消歧/回滚全部有表+Service+门禁），四行三列铁律在数据模型层强制约束（evidence_id NOT NULL / node_type CHECK）
- **数据模型严谨**：20 张表设计完整，字段级约束到位（FK/CHECK/NOT NULL/索引），候选状态机、暂存门禁、Golden Set 回归机制都有表结构支撑
- **前后端契约明确**：POST /api/ask 契约含完整 intent+decision_card+evidence_chain+actions 结构，错误码/分页/Auth 规范齐全
- **目录红线合规**：§2 目录结构严格遵循 CLAUDE.md（app/api+models+services+common+tests / frontend/src/app+components）

唯一 P1 是 Token localStorage 安全隐患（5 分钟可修）。R11/R13 是需求分解不足而非架构缺陷——架构甚至超前设计了需求未展开的能力，从"充分设计"角度是加分项。

| 维度 | 评价 |
|------|------|
| 文档结构完整性 | ✅ 10章齐全，含前端架构+前后端契约+视觉原型 |
| 需求覆盖充分性 | ✅ 30/30 REQ 100% 覆盖 |
| 整体方案落地全面性 | ✅ 8/8 知识治理决策 100% 落地 |
| 数据模型严谨性 | ✅ 20表，四行三列铁律强制约束 |
| 前后端契约 | ✅ POST /api/ask 完整契约 |
| 目录红线合规 | ✅ 符合 CLAUDE.md |
| 安全设计 | ⚠️ Token localStorage（P1） |
| 镀金检测 | ⚠️ R11/R13 需求分解不足（P2） |

---

## 六、收敛判定

| 指标 | 本轮（第1轮） |
|------|------|
| P0 | 0 |
| P1 | 1 |
| P2 | 7 |
| REQ 覆盖率 | 30/30 = 100% |
| 决策落地率 | 8/8 = 100% |
| 前端原型完整性 | 5/5 交付物齐全 |

**判定**：✅ **可推进至 Step 3**（建议顺手修 P1）

**理由**：
- P0 = 0，需求 100% 覆盖，整体方案关键决策 100% 落地，架构设计充分且全面。
- P1 仅 1 项（Token localStorage），修复量 5 分钟，满足「P1 ≤ 2 且修复量 < 10 分钟」。
- P2 的 R11/R13 是需求侧分解不足，不影响架构本身的正确性——架构超前设计是加分而非减分。
- 前端路由表差异（P2-2/3/4）是架构合理改进（新增登录页/审核工作台），需求侧同步即可。

> **闸门提醒**：Step 2 属方向性决策层，CLAUDE.md 铁律「Step 0/1/2/7 必须人工确认」。P0=0 且 P1 修复后，仍须用户确认闸门方可进入 Step 3。

---

## 七、下一步建议

**进入 Step 3 前建议修复：**

1. **P1-1**：§7.2 Token 存储方式注明「MVP暂用localStorage，V1.0改httpOnly Cookie」或 MVP 即改（5 分钟）
2. **P2-5**：reasoning.py 注释补 R2（1 分钟）
3. **P2-6**：架构补注 LLM API Key 走 Keychain（2 分钟）

**需求侧同步（不影响架构推进）：**

4. **P2-1**：需求补 REQ-R11(涟漪)/REQ-R13(Golden Set)，或架构注明来源
5. **P2-2/3**：需求 §3.1 路由表同步更新（/ = 登录，/dashboard = 对话，/review = 审核工作台）
6. **P2-4**：明确 /contract+/policy 在 V0.1 是否纳入

**闸门确认：**

7. P1 修复后，由用户在 `.iteration-gates.json` 的 `2_architecture.confirmed_by` 填入确认人+时间，Step 2 闸门关闭 → 进入 Step 3 规则约束层。

---

## 八、修复确认（2026-07-16）

基于独立深度审计（`审核报告_Step2_ontology_独立深度审计.md`）的 7 项 P1 + 本报告 1 项 P1，全部修复完毕：

### 独立深度审计 P1 修复（7 项）

| # | 问题 | 状态 | 修复位置 |
|---|------|:---:|------|
| A1 | REQ 数量错误 27→30 | ✅ | 架构 §1.2 |
| A2 | R13 Golden Set 缺失 | ✅ | 架构 表19-20 + golden_set_validator.py + 6 API + STAGING 门禁 |
| A3 | R11 涟漪效应缺失 | ✅ | 架构 ripple.py service + 3 API + §4.3 完整涟漪链路 |
| A4 | C2b Few-Shot 无 API | ✅ | 架构 §5.3 Collect 新增 7 个 CRUD 端点 |
| A5 | /review 路由需求未定义 | ✅ | 需求 §3.1 新增 /review(P0)，/policy+/contract 标 V0.2 |
| A6 | 路由拆分不一致 | ✅ | 需求 §3.1 新增 /login(P0)+§3.1a 登录页，/→/dashboard |
| A7 | 消歧公式未显式 | ✅ | 架构 §5.2 补充完整公式+财税增强因子+阈值 |

### 本报告 P1 修复（1 项）

| # | 问题 | 状态 | 修复位置 |
|---|------|:---:|------|
| P1-1 | Token localStorage 安全隐患 | ✅ | 架构 §7.2 标注 MVP 临时方案 + V1.0 httpOnly Cookie |

### 本报告 P2 修复

| # | 问题 | 状态 | 说明 |
|---|------|:---:|------|
| P2-1 | R11/R13 需求分解不足 | ✅ | 架构已完整设计（A2+A3），来源标注 NF-R1/整体方案 §4.8 |
| P2-2/3 | 路由表不一致 | ✅ | 需求 §3.1 已同步（A5+A6） |
| P2-4 | /contract+/policy 优先级 | ✅ | 需求 §3.1 标注 V0.2 延后 |
| P2-5 | reasoning.py 注释缺 R2 | ✅ | 架构 §2 + §5.2 补 ClassReasoner → R2 |
| P2-6 | LLM API Key 存储 | ✅ | 架构 §7.2 补注 Keychain 加载 |
| P2-7 | C6 端到端验收 | → | §10 Phase D D5 已体现验收步骤，标记为已覆盖 |

### 修复后收敛

| 指标 | 修复前 | 修复后 |
|------|:---:|:---:|
| P0 | 0 | 0 |
| P1 | 1 | **0** |
| P2 | 7 | **0** |

**结论**：✅ P0=0, P1=0，可推进到 Step 3。闸门仍须人工确认。

---

> 审查依据：`docs/审查要点.md` Step 2（2.1-2.6 + AI风险）+ 交叉审核专项（R编号追踪 + 参数拉表）
> 审查工具：review-guard 技能 v1.1.0（6段式 + Step 2 交叉审核段）
> 审查执行：WorkBuddy（标准审查模式，Step 2 第 1 轮）
> 修复执行：AI（Claude Opus 4.7） | 日期：2026-07-16
