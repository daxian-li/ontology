# 审核报告：Step 4 — 拆分任务层

> 审查日期：2026-07-16 | 审查轮次：第 1 轮 | 审查视角：项目规划师
> 审查模式：标准审查（文档审查）
> 审查对象：`任务看板.md` Step 4 部分（17 任务 × 4 Phase，第 112-506 行）
> 上游依据：`结构化需求文档_ontology_V1.0.md`（30 REQ）+ `技术架构设计方案_ontology_V1.0.md`（§5.2 Service + §5.3 API + §5.1 数据模型 20 表）+ `整体方案_ontology_V3.0.md`（§4.2 实体类型 10 种）
> 审查重点：**方案→需求→设计→任务拆分的四层一一对照性，是否充分实现**（用户特别要求）

---

## 一、修复确认

> 本轮为 Step 4 首轮审查。Step 2 第 1 轮的 P1（Token localStorage）未修复，已延续到任务层。

| # | Step 2 遗留问题 | 级别 | 修复状态 | 证据 |
|---|---------|------|---------|------|
| P1-1 | §7.2 Token 存 localStorage 违反安全红线 | P1 | ❌ 未修复 | Task A2 验收标准3（第150行）仍写「生成临时 token，localStorage 存储」 |

**修复率**：0/1 = 0%。Step 2 的 P1 未修复即进入 Step 4，且任务看板按未修复的架构设计拆分了任务，导致安全隐患向下传导。

---

## 二、验证详情

> 以下对 3 个 P1 逐项展开。

### P1-1　Task A3 实体类型 8 种 vs 整体方案/架构 10 种

**位置**：Task A3 验收标准 3（任务看板第 171 行）
```
data/schemas/tbox_entity_types.yaml 定义 8 种实体类型
（Regulation/TaxType/Scenario/Rule/Parameter/Action/Risk/Enterprise）
```

**对照**：
| 来源 | 实体类型数 | 含 Tenant/User？ |
|------|:--------:|:--------------:|
| 整体方案 §4.2（第574行） | **10 种** | ✅ 含（变更摘要注明「+Tenant/User」） |
| 架构 §5.1 数据模型 | 表12 enterprises + 表13 tenants + 表14 users | ✅ 有表 |
| 架构 §2 目录 | `enterprise.py # enterprises / tenants / users` | ✅ 有 |
| **Task A3 验收标准** | **8 种** | ❌ **缺 Tenant + User** |

**影响**：整体方案 V3.0 升级时明确把实体类型从 8 种扩为 10 种（+Tenant/User 预留多租户），架构数据模型也建了 tenants/users 表。但 Task A3 验收标准只要求定义 8 种 TBox 实体类型——若按此执行，TBox YAML Schema 会缺 Tenant/User 定义，导致 Step 5 编码时 Schema 校验无法识别 Tenant/User 实体（命中审查要点 4.1「涉及文件列表完整」、4.6「无幻觉模块」、交叉审核「参数三方一致性」）。

**修复建议**：Task A3 验收标准 3 改为「定义 10 种实体类型（Regulation/TaxType/Enterprise/**Tenant/User**/Scenario/Rule/Parameter/Action/Risk）」。

**工作量**：2 分钟

---

### P1-2　API 端点系统性不一致：任务看板 vs 架构 §5.3 契约

**位置**：多个任务的验收标准中的 API 端点 vs 架构 §5.3 API 端点清单

**对照表**：

| 任务 | 任务看板 API | 架构 §5.3 API | 一致？ |
|------|------------|-------------|:------:|
| B2 | `POST /api/organize/dedup` | `POST /api/organize/dedup/run` | ⚠️ 路径差 `/run` |
| B2 | `POST /api/organize/classify` | `POST /api/organize/classify/{id}` | ⚠️ 缺路径参数 |
| B2 | `POST /api/organize/hierarchy` | `POST /api/organize/hierarchy/infer` | ⚠️ 路径差 `/infer` |
| B3 | `POST /api/build/classify-tier` | `POST /api/build/layer-judgment/{id}` | ❌ 路径名完全不同 |
| B3 | `POST /api/build/create-nodes` | `POST /api/build/nodes` | ⚠️ 多 `create-` 前缀 |
| B3 | `POST /api/build/create-edges` | `POST /api/build/edges` | ⚠️ 多 `create-` 前缀 |
| B3 | `GET /api/build/validate-schema` | `POST /api/build/schema/validate` | ❌ 方法+路径不同 |
| B4 | `POST /api/staging/submit` | `POST /api/build/staging/batch` | ❌ 前缀+路径不同 |
| B4 | `POST /api/staging/publish/{id}` | `POST /api/build/staging/publish/{id}` | ⚠️ 缺 `/build` 前缀 |
| B4 | `POST /api/staging/rollback/{id}` | `POST /api/build/staging/rollback/{id}` | ⚠️ 缺 `/build` 前缀 |
| C2 | `POST /api/feedback` | `POST /api/ask/feedback/{thread_id}` | ❌ 路径+参数完全不同 |
| D3 | `GET /api/search?q=...` | `GET /api/knowledge/search` | ❌ 前缀不同 |

**影响**：12 处 API 端点不一致，其中 5 处是实质性差异（路径名完全不同/前缀不同/HTTP 方法不同）。Step 5 编码时，前端 Task（B5/C3/D2）按任务看板 API 实现，后端 Task（B2/B3/B4/C2/D3）若按架构 §5.3 实现，前后端接口不匹配导致集成失败。这是「设计→任务」传导断裂的典型（命中审查要点 4.1「涉及文件列表完整」、4.3「依赖关系」、交叉审核「接口签名一致性」、历史教训 #7 接口描述与实际签名不符）。

**修复建议**：以架构 §5.3 API 端点清单为权威源（架构是 Step 2 确认的契约），统一任务看板所有 API 端点引用。逐任务核对修正。

**工作量**：15 分钟

---

### P1-3　Token 存 localStorage 延续到任务层（Step 2 P1 未修复）

**位置**：Task A2 验收标准 3（任务看板第 150 行）
```
/login 页面：演示模式一键进入（生成临时 token，localStorage 存储）
```

**影响**：Step 2 审计已指出 Token 存 localStorage 违反安全红线（Never Do「Token 未存 localStorage」），但未修复即进入 Step 4。任务看板按未修复的架构拆分了 Task A2，验收标准明确要求 localStorage 存储——Step 5 编码将直接实现此反模式。

**修复建议**：Task A2 验收标准 3 改为「演示模式一键进入（生成临时 token，httpOnly Cookie 存储）」或注明「MVP 暂用 localStorage，V1.0 改 httpOnly Cookie」。

**工作量**：2 分钟

---

## 三、新增问题清单

### P0（阻塞）

| # | 问题 | 位置 | 影响 | 修复建议 | 工作量 |
|---|------|------|------|---------|--------|
| — | 无 | — | — | — | — |

**P0 = 0**

### P1（重要）

| # | 问题 | 位置 | 影响 | 修复建议 | 工作量 |
|---|------|------|------|---------|--------|
| P1-1 | Task A3 实体类型 8种，缺 Tenant/User（方案/架构=10种） | 任务看板第171行 | TBox Schema 缺 Tenant/User，编码时实体校验失败 | 改为 10 种 | 2分钟 |
| P1-2 | API 端点 12 处与架构§5.3不一致（5处实质性差异） | B2/B3/B4/C2/D3 验收标准 | 前后端接口不匹配，集成失败 | 以架构§5.3为权威源统一 | 15分钟 |
| P1-3 | Token localStorage 延续（Step 2 P1未修复） | Task A2 第150行 | 安全反模式编码落地 | 改 httpOnly Cookie 或注明临时性 | 2分钟 |

### P2（改善）

| # | 问题 | 位置 | 修复建议 |
|---|------|------|---------|
| P2-1 | R11(涟漪)/R13(Golden Set) 延续：Task C1 验收标准含 RippleScanner/GoldenSetRunner，需求未定义 REQ-R11/R13 | Task C1 第315-316行 | 需求补 REQ-R11/R13，或任务注明来源(NF-R1/§4.8) |
| P2-2 | Task A3 表数量 18 vs 架构 20：可能漏 extraction_metrics 表(架构表18) | Task A3 涉及文件 | 补 extraction_metrics.py 到涉及文件 |
| P2-3 | D2 依赖 B3 可能多余：D2 验收用种子数据(A3产出)，A3已建表+种子 | 依赖图第486行 | D2 依赖改为 A3（种子数据）+ A2（前端骨架） |
| P2-4 | 部分验收标准模糊：A4「核对一致」、D5「有效DecisionCard」 | Task A4标准1 / Task D5标准4 | A4 明确核对项清单；D5 改为「结论+依据+置信度+不确定项完整」 |
| P2-5 | Task C1 边界偏大：含 R1-R5 + R11 + R13 + D1a(计算器)，6个Service组件 | Task C1 | 可拆为 C1a(推理核心R1-R5) + C1b(治理R11/R13) + C1c(计算器D1a)，但当前粒度可接受 |

---

## 四、质量评估

**总体评价**：

任务看板 Step 4 部分结构清晰——17 任务 × 4 Phase（Foundation/构建时/运行时/集成打磨），按架构 §10 的 4 Phase 结构组织，每任务含 REQ 映射+依赖+涉及文件+验收标准，符合审查要点 4.4「任务独立可完成性」的基本要求。任务依赖图无循环，import 顺序正确，门禁任务（D5 端到端验收）放在最后。

**四层一一对照性评估**：

| 对照层 | 覆盖率 | 评价 |
|--------|:------:|------|
| 方案能力 → 需求 REQ | 100% | Step 1 已验证（19 能力全覆盖） |
| 需求 REQ → 任务 | **30/30 = 100%** | ✅ 每 REQ 有任务对应（见下方矩阵） |
| 架构设计 → 任务涉及文件 | **⚠️ ~90%** | Task A3 实体类型 8≠10、表数 18≠20 |
| 架构 API 契约 → 任务 API | **⚠️ ~60%** | 12 处不一致，5 处实质性差异 |

**"充分实现"验证**：需求层 100% 充分覆盖（30 REQ 全有任务），但**设计层传导不充分**——任务看板的 API 端点和实体类型与架构契约不一致，导致"设计→任务"层断裂。若不修复，Step 5 编码时前后端会按不同 API 实现。

### 需求 → 任务覆盖矩阵（30 REQ）

| REQ | 优先级 | 任务 | 覆盖？ |
|-----|:------:|------|:------:|
| C1/C2/C2a/C2b/C3 | P0/P0/P0/P1/P0 | Task B1 | ✅ |
| C6 | P1 | Task D5 | ✅ |
| O0 | P0 | Task B5 | ✅ |
| O1/O2/O2a/O3/O4 | P0×5 | Task B2 | ✅ |
| B1/B1a/B2 | P0×3 | Task B3 | ✅ |
| B1b | P0 | Task B4 | ✅ |
| B4 | P0 | Task A3 + B3 | ✅ |
| S1 | P0 | Task A3 + D3 | ✅ |
| S2 | P0 | Task D1 | ✅ |
| S3 | P0 | Task A3 | ✅ |
| S4 | P1 | Task B4 | ✅ |
| R1/R2/R3/R4/R5 | P0×5 | Task C1 | ✅ |
| D1/D2 | P0×2 | Task C2 | ✅ |
| D1a | P0 | Task C1 | ✅ |
| D4 | P1 | Task C2 | ✅ |

**REQ 覆盖率**：30/30 = **100%** ✅（与任务看板声称一致）

### 依赖关系验证

| 检查项 | 结果 |
|--------|:----:|
| 无循环依赖 | ✅ |
| import 顺序正确（被依赖的先建） | ✅ |
| 数据流顺序正确（A产出→B消费） | ✅ |
| 门禁任务在最后（D5） | ✅ |
| 并行任务无依赖（A1∥A2） | ✅ |

---

## 五、收敛判定

| 指标 | 本轮（第1轮） |
|------|------|
| P0 | 0 |
| P1 | 3 |
| P2 | 5 |
| REQ 覆盖率 | 30/30 = 100% |
| 依赖图正确性 | ✅ 无循环 |
| API 契约一致性 | ⚠️ 12处不一致（5处实质性） |

**判定**：⚠️ **建议修复 3 个 P1 后再进入 Step 5**

**理由**：
- P0 = 0，REQ 100% 覆盖，依赖图正确，任务结构清晰。
- 但 **P1-2（API 端点系统性不一致）是"设计→任务"传导断裂**——12 处 API 不一致会导致 Step 5 编码时前后端按不同契约实现，集成阶段必然返工。这是"充分实现"的核心障碍：需求层充分（100%），但设计层传导不充分（API 契约未忠实传导到任务）。
- P1-1（实体类型 8≠10）和 P1-3（Token localStorage）修复量极小（各 2 分钟）。
- 3 个 P1 合计修复约 19 分钟，修复后即可进入 Step 5。

---

## 六、下一步建议

**进入 Step 5 前必须修复（按优先级）：**

1. **P1-2**：以架构 §5.3 API 端点清单为权威源，统一任务看板 B2/B3/B4/C2/D3 的 API 路径（15 分钟）
2. **P1-1**：Task A3 验收标准 3 实体类型 8→10 种（+Tenant/User）（2 分钟）
3. **P1-3**：Task A2 验收标准 3 Token 存储改 httpOnly Cookie 或注明临时性（2 分钟）

**建议同步修复（P2）：**

4. **P2-1**：Task C1 注明 R11/R13 来源（NF-R1/§4.8），或需求补 REQ-R11/R13
5. **P2-2**：Task A3 涉及文件补 extraction_metrics.py
6. **P2-3**：D2 依赖改为 A3（种子数据）
7. **P2-4**：A4/D5 模糊验收标准明确化

**闸门确认：**

8. 3 个 P1 修复后，由用户在 `.iteration-gates.json` 的 `4_tasks_split.confirmed_by` 填入确认人+时间，Step 4 闸门关闭 → 进入 Step 5 AI 编码层。

---

> 审查依据：`docs/审查要点.md` Step 4（4.1-4.6 + AI风险）+ 交叉审核专项（接口签名一致性 + 逆追踪防镀金）
> 审查工具：review-guard 技能 v1.1.0（6段式 + R编号追踪 + 依赖图验证）
> 审查执行：WorkBuddy（标准审查模式，Step 4 第 1 轮）
