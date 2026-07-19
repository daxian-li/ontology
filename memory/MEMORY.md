# 记忆索引

> 此文件在每次会话启动时自动加载到 AI 上下文。保持精简。

---

## 项目记忆

- [踩坑自动检索](pitfalls_rule) — 编码前 `mempalace search "<文件名>" --wing <项目名> --room pitfalls`，S级坑存 project_template/pitfalls 跨项目共享。踩坑从审核报告/对话记录/情绪信号三源自动提炼，无需手动录入。判断标准：会导致运行时崩溃/数据损坏/安全问题才是坑，代码风格/规范不是坑。

---

- [统一管理规则](unified_mgmt_rule) — 编码前先查 `docs/other/统一管理清单.md` 确认新增模块归属；新增枚举/标签/分类/关键词走 SSOT 引用不要重定义。全局清单 `docs/other/全局统一管理清单.md` 20 项全部项目必须落实。

---

## 行业追踪

- [本体论行业动态周报](industry_weekly) — 每周一自动采集本体论/Palantir 行业文章，生成周报到 `docs/industry-reports/`。首批 6 篇文章已归档 MemPalace `ontology/industry-news`。6 个核心源头：知北、数据思考、智能化转型、智域探索者、正正AI杂说、代码萌新充电站。

## 品牌架构

- [YCA + OOE 双轮品牌](brand_yca_ooe) — 对外品牌「源策 YCA（YuanCe Agent）」面向 SMB 的企业决策Agent；内部技术品牌「OOE（OntoOrigin Engine）」本源本体引擎。YCA 是 OOE 的第一个应用实例。闭源 + 免费额度 + MCP 开放。

## 最新动态

- 2026-07-13: YCA + OOE 双轮品牌架构确立，开源策略全面转向闭源
- 2026-07-03: 项目开项，OOE 方向回归引擎本质
