# 改进建议库 — 数据库 Schema 设计

> OOE 改进建议生产线从 Markdown 文件升级为 SQLite 数据库，与 OOE 本体引擎共用 `oo.db`，独立 schema 前缀 `imp_`。
>
> 版本：V1.0 | 日期：2026-07-15 | 计划实施版本：V0.1

---

## 一、与 OOE 本体的关系

```
oo.db
├── kg_nodes / kg_edges / knowledge_blocks / ...   ← OOE 本体引擎（第4章）
├── imp_sources                                       ← 改进建议库（本文档）
├── imp_suggestions
├── imp_suggestion_events
├── imp_taglines
├── imp_reviews
└── imp_tags
```

**边界**：改进建议库不进入 KG 推理链，不参与 OAG 管线。它是辅助决策系统，帮助团队管理改进方向。将来 YCA 前端可以通过统一 API 查询。

---

## 二、表结构

### 2.1 imp_sources（来源表）

每篇采集的文章、竞品分析、学术论文各一条记录。

```sql
CREATE TABLE imp_sources (
    id              TEXT PRIMARY KEY,              -- src_{timestamp}_{hash8}
    title           TEXT NOT NULL,                 -- 文章标题
    url             TEXT,                          -- 原文链接
    author          TEXT,                          -- 作者
    source_type     TEXT NOT NULL CHECK(source_type IN (
                        'article',                 --   头条/公众号文章
                        'competitor',              --   竞品分析
                        'paper',                   --   学术论文
                        'weekly_report',           --   周报发现
                        'manual'                   --   人工输入
                    )),
    published_date  TEXT,                          -- 原文发布日期
    collected_date  TEXT NOT NULL DEFAULT (date('now')),  -- 采集日期
    raw_file        TEXT,                          -- 归档文件路径（docs/collect/{slug}.md）
    analysis_file   TEXT,                          -- 分析文件路径（docs/improvements/articles/{slug}.md）
    status          TEXT NOT NULL DEFAULT 'collected' CHECK(status IN (
                        'collected',               --   已采集，待分析
                        'analyzed',                --   已分析
                        'skipped'                  --   跳过（无实质内容）
                    )),
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);
```

### 2.2 imp_suggestions（建议表）

每一条改进建议。

```sql
CREATE TABLE imp_suggestions (
    id              TEXT PRIMARY KEY,              -- sug_{YYYYMMDD}_{序号}
    source_id       TEXT NOT NULL REFERENCES imp_sources(id),
    title           TEXT NOT NULL,                 -- 一句话描述
    description     TEXT,                          -- 详细说明（Markdown）
    level           TEXT NOT NULL CHECK(level IN ('L0','L1','L2','L3')),
    domain          TEXT NOT NULL CHECK(domain IN (
                        'collect',                 --   采集
                        'organize',                --   梳理
                        'build',                   --   建设
                        'store',                   --   存储
                        'reason',                  --   推理
                        'decide',                  --   决策Agent
                        'cross'                    --   跨域
                    )),
    status          TEXT NOT NULL DEFAULT 'proposed' CHECK(status IN (
                        'proposed',                --   已提出
                        'evaluating',              --   评估中
                        'adopted',                 --   已采纳（记录采纳版本）
                        'implemented',             --   已实现
                        'rejected',                --   已拒绝
                        'watching',                --   观望中
                        'archived'                 --   已归档
                    )),
    adopted_version TEXT,                          -- 采纳的 OOE 版本（如 V0.1）
    rejected_reason TEXT,                          -- 拒绝原因
    watch_until     TEXT,                          -- 观望截止日期
    next_review     TEXT,                          -- 下次复查日期
    upgrade_count   INTEGER NOT NULL DEFAULT 0,    -- 被不同来源独立提出的次数（升级规则用）
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX idx_sug_level ON imp_suggestions(level);
CREATE INDEX idx_sug_status ON imp_suggestions(status);
CREATE INDEX idx_sug_domain ON imp_suggestions(domain);
CREATE INDEX idx_sug_source ON imp_suggestions(source_id);
```

### 2.3 imp_suggestion_events（状态变更日志）

每一条建议的每一次状态变更，不可删除（审计追溯）。

```sql
CREATE TABLE imp_suggestion_events (
    id              TEXT PRIMARY KEY,              -- evt_{timestamp}_{hash6}
    suggestion_id   TEXT NOT NULL REFERENCES imp_suggestions(id),
    from_status     TEXT,                          -- 变更前状态（NULL = 新建）
    to_status       TEXT NOT NULL,                 -- 变更后状态
    changed_by      TEXT NOT NULL DEFAULT 'system',-- system / 人工 ID
    comment         TEXT,                          -- 变更说明
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX idx_evt_sug ON imp_suggestion_events(suggestion_id);
```

### 2.4 imp_taglines（营销金句表）

```sql
CREATE TABLE imp_taglines (
    id              TEXT PRIMARY KEY,              -- tag_{timestamp}_{hash6}
    source_id       TEXT NOT NULL REFERENCES imp_sources(id),
    content         TEXT NOT NULL,                 -- 金句内容
    source_type     TEXT NOT NULL CHECK(source_type IN ('original', 'adapted')),
    scenario        TEXT NOT NULL CHECK(scenario IN (
                        'website',                 --   官网首页
                        'pitch',                   --   投资人 Pitch
                        'customer',                --   客户沟通
                        'blog',                    --   技术博客
                        'recruit'                  --   招聘
                    )),
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX idx_tag_source ON imp_taglines(source_id);
CREATE INDEX idx_tag_scenario ON imp_taglines(scenario);
```

### 2.5 imp_reviews（定期复盘表）

月度/季度的复盘结论。

```sql
CREATE TABLE imp_reviews (
    id              TEXT PRIMARY KEY,              -- rev_{YYYYMMDD}
    review_type     TEXT NOT NULL CHECK(review_type IN ('monthly', 'quarterly')),
    period_start    TEXT NOT NULL,                 -- 复盘期间开始
    period_end      TEXT NOT NULL,                 -- 复盘期间结束
    summary         TEXT NOT NULL,                 -- 复盘摘要
    stats_before    TEXT,                          -- 复盘前统计 JSON
    stats_after     TEXT,                          -- 复盘后统计 JSON
    report_file     TEXT,                          -- 复盘报告路径
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);
```

### 2.6 imp_tags（标签表）

建议的多维标签（多对多通过 JSON 数组存储，SQLite 原生支持）。

```sql
CREATE TABLE imp_tags (
    id              TEXT PRIMARY KEY,
    suggestion_id   TEXT NOT NULL REFERENCES imp_suggestions(id),
    tag             TEXT NOT NULL,                 -- 如 '性能', '安全', '体验', '成本'
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX idx_tag_sug ON imp_tags(suggestion_id);
CREATE INDEX idx_tag_name ON imp_tags(tag);
```

---

## 三、视图

### 3.1 v_suggestions_active（活跃建议）

```sql
CREATE VIEW v_suggestions_active AS
SELECT s.*, src.title AS source_title, src.url AS source_url
FROM imp_suggestions s
JOIN imp_sources src ON s.source_id = src.id
WHERE s.status NOT IN ('archived');
```

### 3.2 v_suggestions_by_level（按级别统计）

```sql
CREATE VIEW v_suggestions_by_level AS
SELECT 
    level,
    COUNT(*) AS total,
    SUM(CASE WHEN status = 'adopted' THEN 1 ELSE 0 END) AS adopted,
    SUM(CASE WHEN status = 'implemented' THEN 1 ELSE 0 END) AS implemented,
    SUM(CASE WHEN status = 'evaluating' THEN 1 ELSE 0 END) AS evaluating,
    SUM(CASE WHEN status = 'watching' THEN 1 ELSE 0 END) AS watching
FROM imp_suggestions
WHERE status != 'archived'
GROUP BY level
ORDER BY level;
```

### 3.3 v_upgrade_candidates（待升级建议）

同一建议被 3+ 篇文章独立提出时自动触发升级。

```sql
CREATE VIEW v_upgrade_candidates AS
SELECT id, title, level, upgrade_count,
    CASE 
        WHEN upgrade_count >= 3 AND level = 'L3' THEN '→ L2'
        WHEN upgrade_count >= 3 AND level = 'L2' THEN '→ L1'
        WHEN upgrade_count >= 3 AND level = 'L1' THEN '→ L0'
        ELSE NULL
    END AS suggested_upgrade
FROM imp_suggestions
WHERE upgrade_count >= 3 AND status IN ('evaluating', 'watching');
```

---

## 四、API 设计（OOE 引擎侧）

V0.1 提供最小查询接口，后续版本扩展。

```
GET  /api/improvements/suggestions?level=L0&status=adopted   # 按级别+状态筛选
GET  /api/improvements/suggestions/{id}                       # 单条详情（含事件链）
POST /api/improvements/suggestions/{id}/event                 # 追加状态变更
GET  /api/improvements/suggestions/{id}/timeline              # 状态变更时间线
GET  /api/improvements/stats                                  # 统计概览（按级别/状态/域）
GET  /api/improvements/taglines?scenario=customer             # 按场景取金句
GET  /api/improvements/reviews?type=monthly                   # 复盘记录
```

---

## 五、迁移路径

### Phase 1：当前（Step 0，Markdown）

```
docs/improvements/INDEX.md          ← 手动维护表格
docs/improvements/articles/*.md     ← 手动撰写
docs/improvements/marketing/*.md    ← 手动维护
```

### Phase 2：迁移脚本（Step 5 编码时）

```bash
python scripts/migrate_improvements.py \
  --from docs/improvements/INDEX.md \
  --to oo.db:imp_suggestions
```

脚本读取 INDEX.md 的 Markdown 表格，解析每行 → INSERT INTO imp_suggestions，关联文章文件路径。

### Phase 3：原生数据库（V0.1 起）

所有新增建议直接写入 `oo.db`，定时任务（配方 7/8）自动写入，YCA 前端通过 API 查询和展示。
