"""从 V10 tax-coach-eval/data/eval.db 提取精华种子数据 → OOE 格式。

策略：
  1. 提取有 element_type 的 axiom（质量信号）→ 每域最多 20 条
  2. 提取与选中 axiom 通过 edge 关联的 theorem
  3. 提取选中节点间的 edges
  4. 提取关联 knowledge_blocks（有 credibility_level 的优先）
  5. 提取关联 derived_params 和 kg_rules

用法：
  python3 tools/extract_v10_seed.py
  → 输出 data/seed_v10_data.py（可直接 import 的 Python 模块）

V10 eval.db 为空时降级：仅输出占位数据。
"""

import sqlite3
import sys
from pathlib import Path
from datetime import datetime

PROJECT_ROOT = Path(__file__).resolve().parent.parent
V10_DB = Path("/Users/huage/WorkBuddy/tax-coach-eval/data/eval.db")
OUTPUT = PROJECT_ROOT / "data" / "seed_v10_data.py"

# 每域最多提取的 axiom 数量
MAX_AXIOMS_PER_DOMAIN = 20
MAX_TOTAL_AXIOMS = 100

NOW = datetime.utcnow().isoformat()

# ── 字段映射 ──
# V10 kg_nodes → OOE kg_nodes
# V10.name → OOE.label
# V10.content → OOE.definition
# V10.node_type → OOE.node_type (axiom/theorem)
# V10.domain_id → OOE.domain_id
# V10.legal_ref → OOE.legal_ref
# V10.element_type → OOE.element_type
# V10.subgraph → OOE.cluster_id (近似)
# V10.node_class → 信息性，不直接映射


def connect():
    if not V10_DB.exists():
        print(f"❌ V10 数据库不存在: {V10_DB}", file=sys.stderr)
        return None
    size = V10_DB.stat().st_size
    if size == 0:
        print(f"❌ V10 数据库为空: {V10_DB}", file=sys.stderr)
        return None
    print(f"✓ V10 数据库: {V10_DB} ({size / 1024 / 1024:.0f} MB)")
    conn = sqlite3.connect(str(V10_DB))
    conn.row_factory = sqlite3.Row
    return conn


def extract_axioms(conn, limit_per_domain=MAX_AXIOMS_PER_DOMAIN):
    """提取高质量 axiom：有 element_type 的优先，每域最多 N 条"""
    domains = conn.execute("""
        SELECT domain_id, COUNT(*) as cnt
        FROM kg_nodes
        WHERE node_type = 'axiom'
          AND element_type IS NOT NULL AND element_type != ''
        GROUP BY domain_id
        ORDER BY cnt DESC
    """).fetchall()

    axioms = []
    seen_ids = set()

    for row in domains:
        dom = row["domain_id"]
        batch = conn.execute("""
            SELECT node_id, domain_id, name, content, node_type, node_class,
                   legal_ref, subgraph, element_type,
                   CASE WHEN element_type IS NOT NULL AND element_type != '' THEN 1 ELSE 0 END as has_et
            FROM kg_nodes
            WHERE node_type = 'axiom' AND domain_id = ?
            ORDER BY has_et DESC, name
            LIMIT ?
        """, (dom, limit_per_domain)).fetchall()

        for r in batch:
            if r["node_id"] not in seen_ids:
                seen_ids.add(r["node_id"])
                axioms.append(dict(r))
                if len(axioms) >= MAX_TOTAL_AXIOMS:
                    break
        if len(axioms) >= MAX_TOTAL_AXIOMS:
            break

    print(f"  提取 {len(axioms)} 条 axiom")
    return axioms


def extract_theorems(conn, max_per_domain=15, max_total=200):
    """独立提取 theorem（不依赖 edge 连通性）—— 每域最多 N 条"""
    domains = conn.execute("""
        SELECT domain_id, COUNT(*) as cnt
        FROM kg_nodes
        WHERE node_type = 'theorem'
        GROUP BY domain_id
        ORDER BY cnt DESC
    """).fetchall()

    theorems = []
    seen_ids = set()

    for row in domains:
        dom = row["domain_id"]
        batch = conn.execute("""
            SELECT node_id, domain_id, name, content, node_type, node_class,
                   legal_ref, subgraph, element_type,
                   LENGTH(content) as content_len
            FROM kg_nodes
            WHERE node_type = 'theorem' AND domain_id = ?
            ORDER BY content_len DESC, name
            LIMIT ?
        """, (dom, max_per_domain)).fetchall()

        for r in batch:
            if r["node_id"] not in seen_ids:
                seen_ids.add(r["node_id"])
                theorems.append(dict(r))
                if len(theorems) >= max_total:
                    break
        if len(theorems) >= max_total:
            break

    print(f"  提取 {len(theorems)} 条 theorem（独立选取，不依赖 edge）")
    return theorems


def extract_edges(conn, all_node_ids, max_edges=500):
    """提取选中节点之间的 edges（双向匹配）"""
    if not all_node_ids:
        return []

    # 分批查询避免参数过多
    batch_size = 100
    edge_set = {}  # deduplicate by (from, to, type)

    for i in range(0, len(all_node_ids), batch_size):
        batch = all_node_ids[i:i + batch_size]
        placeholders = ",".join("?" for _ in batch)

        rows = conn.execute(f"""
            SELECT from_node_id, to_node_id, label, relation_type
            FROM kg_edges
            WHERE from_node_id IN ({placeholders})
               OR to_node_id IN ({placeholders})
            LIMIT ?
        """, batch * 2 + [max_edges]).fetchall()

        for r in rows:
            key = (r["from_node_id"], r["to_node_id"], r["relation_type"])
            if key not in edge_set:
                edge_set[key] = dict(r)
                if len(edge_set) >= max_edges:
                    break

        if len(edge_set) >= max_edges:
            break

    result = list(edge_set.values())[:max_edges]
    print(f"  提取 {len(result)} 条 edge（{len(all_node_ids)} 个节点范围内）")
    return result


def extract_blocks(conn, all_node_ids, max_blocks=300):
    """提取与选中节点关联的 knowledge_blocks"""
    if not all_node_ids:
        return []

    # V10 knowledge_blocks 通过 kg_node_ids JSON 数组关联
    blocks = conn.execute("""
        SELECT block_id, cluster_id, block_type, title, content,
               credibility_level, source, quality
        FROM knowledge_blocks
        WHERE credibility_level IS NOT NULL AND credibility_level != ''
        ORDER BY
            CASE WHEN credibility_level = 'theorem' THEN 0 ELSE 1 END,
            block_id
        LIMIT ?
    """, (max_blocks,)).fetchall()

    result = [dict(r) for r in blocks]
    print(f"  提取 {len(result)} 条 knowledge_block")
    return result


def extract_params(conn, max_params=200):
    """提取 derived_params"""
    params = conn.execute("""
        SELECT domain_id, param_name, param_value, param_type,
               theorem_id, description, effective_date, expire_date
        FROM derived_params
        WHERE domain_id IN ('B1','B2','B3','B4','B5','B6','B7','B8','B9')
        ORDER BY domain_id, param_name
        LIMIT ?
    """, (max_params,)).fetchall()

    result = [dict(r) for r in params]
    print(f"  提取 {len(result)} 条 derived_param")
    return result


def extract_rules(conn, max_rules=200):
    """提取 kg_rules"""
    rules = conn.execute("""
        SELECT rule_id, domain_id, rule_name, rule_level,
               if_condition, then_conclusion, exceptions,
               credibility, status
        FROM kg_rules
        WHERE domain_id IN ('B1','B2','B3','B4','B5','B6','B7','B8','B9')
        ORDER BY
            CASE WHEN credibility = 'theorem' THEN 0 ELSE 1 END,
            domain_id, rule_name
        LIMIT ?
    """, (max_rules,)).fetchall()

    result = [dict(r) for r in rules]
    print(f"  提取 {len(result)} 条 kg_rule")
    return result


def escape_str(s):
    """转义字符串以便 Python 源码输出"""
    if s is None:
        return "None"
    s = s.replace("\\", "\\\\")
    s = s.replace('"', '\\"')
    s = s.replace("\n", "\\n")
    return f'"{s}"'


def generate_python(axioms, theorems, edges, blocks, params, rules):
    """生成 seed_v10_data.py"""
    lines = []
    lines.append('"""V10 种子数据 — 自动提取自 tax-coach-eval/data/eval.db')
    lines.append(f'提取时间: {NOW}')
    lines.append(f'统计: {len(axioms)} axioms, {len(theorems)} theorems, {len(edges)} edges, {len(blocks)} blocks, {len(params)} params, {len(rules)} rules')
    lines.append('"""')
    lines.append('')
    lines.append('from datetime import datetime')
    lines.append('')
    lines.append('NOW = datetime.utcnow()')
    lines.append('')
    lines.append('SOURCE_BATCH = "v10-extract-v1"')
    lines.append('')

    # ── V10_AXIOMS ──
    lines.append("# ═══════════════════════════════════════════════")
    lines.append(f"# {len(axioms)} axioms（来自 V10）")
    lines.append("# ═══════════════════════════════════════════════")
    lines.append("V10_AXIOMS = [")
    for a in axioms:
        lines.append("    {")
        lines.append(f'        "label": {escape_str(a.get("name") or "")},')
        lines.append(f'        "node_type": "axiom",')
        lines.append(f'        "definition": {escape_str(a.get("content") or "")},')
        lines.append(f'        "domain_id": {escape_str(a.get("domain_id") or "")},')
        lines.append(f'        "cluster_id": {escape_str(a.get("subgraph") or a.get("cluster_id"))},')
        lines.append(f'        "legal_ref": {escape_str(a.get("legal_ref") or "")},')
        lines.append(f'        "element_type": {escape_str(a.get("element_type") or "")},')
        lines.append(f'        "v10_node_id": {escape_str(a.get("node_id") or "")},')
        lines.append("    },")
    lines.append("]")
    lines.append("")

    # ── V10_THEOREMS ──
    lines.append("# ═══════════════════════════════════════════════")
    lines.append(f"# {len(theorems)} theorems（来自 V10）")
    lines.append("# ═══════════════════════════════════════════════")
    lines.append("V10_THEOREMS = [")
    for t in theorems:
        lines.append("    {")
        lines.append(f'        "label": {escape_str(t.get("name") or "")},')
        lines.append(f'        "node_type": "theorem",')
        lines.append(f'        "definition": {escape_str(t.get("content") or "")},')
        lines.append(f'        "domain_id": {escape_str(t.get("domain_id") or "")},')
        lines.append(f'        "cluster_id": {escape_str(t.get("subgraph"))},')
        lines.append(f'        "element_type": {escape_str(t.get("element_type") or "")},')
        lines.append(f'        "v10_node_id": {escape_str(t.get("node_id") or "")},')
        lines.append("    },")
    lines.append("]")
    lines.append("")

    # ── V10_EDGES ──
    lines.append("# ═══════════════════════════════════════════════")
    lines.append(f"# {len(edges)} edges（来自 V10）")
    lines.append("# 使用 v10_node_id 引用，导入时需解析为 OOE ID")
    lines.append("# ═══════════════════════════════════════════════")
    lines.append("V10_EDGES = [")
    for e in edges:
        lines.append("    {")
        lines.append(f'        "from_v10_id": {escape_str(e.get("from_node_id") or "")},')
        lines.append(f'        "to_v10_id": {escape_str(e.get("to_node_id") or "")},')
        lines.append(f'        "relation_type": {escape_str(e.get("relation_type") or "relates_to")},')
        lines.append(f'        "label": {escape_str(e.get("label") or "")},')
        lines.append("    },")
    lines.append("]")
    lines.append("")

    # ── V10_BLOCKS ──
    lines.append("# ═══════════════════════════════════════════════")
    lines.append(f"# {len(blocks)} knowledge_blocks（来自 V10）")
    lines.append("# ═══════════════════════════════════════════════")
    lines.append("V10_BLOCKS = [")
    for b in blocks:
        cred = b.get("credibility_level") or "corollary"
        domain = b.get("cluster_id", "").split("_")[1] if "_" in (b.get("cluster_id") or "_") else (b.get("cluster_id") or "")
        lines.append("    {")
        lines.append(f'        "title": {escape_str(b.get("title") or "")},')
        lines.append(f'        "block_type": {escape_str(b.get("block_type") or "definition")},')
        lines.append(f'        "domain_id": {escape_str(domain)},')
        lines.append(f'        "cluster_id": {escape_str(b.get("cluster_id") or "")},')
        lines.append(f'        "content": {escape_str(b.get("content") or "")},')
        lines.append(f'        "credibility": {escape_str(cred)},')
        lines.append(f'        "v10_block_id": {escape_str(b.get("block_id") or "")},')
        lines.append("    },")
    lines.append("]")
    lines.append("")

    # ── V10_PARAMS ──
    lines.append("# ═══════════════════════════════════════════════")
    lines.append(f"# {len(params)} derived_params（来自 V10）")
    lines.append("# ═══════════════════════════════════════════════")
    lines.append("V10_PARAMS = [")
    for p in params:
        lines.append("    {")
        lines.append(f'        "name": {escape_str(p.get("param_name") or "")},')
        lines.append(f'        "value": {escape_str(p.get("param_value") or "")},')
        lines.append(f'        "unit": {escape_str(p.get("param_type") or "")},')
        lines.append(f'        "description": {escape_str(p.get("description") or "")},')
        lines.append(f'        "effective_date": {escape_str(p.get("effective_date") or "")},')
        lines.append(f'        "expire_date": {escape_str(p.get("expire_date") or "")},')
        lines.append("    },")
    lines.append("]")
    lines.append("")

    # ── V10_RULES ──
    lines.append("# ═══════════════════════════════════════════════")
    lines.append(f"# {len(rules)} kg_rules（来自 V10）")
    lines.append("# ═══════════════════════════════════════════════")
    lines.append("V10_RULES = [")
    for r in rules:
        cred = r.get("credibility") or "corollary"
        lines.append("    {")
        lines.append(f'        "name": {escape_str(r.get("rule_name") or "")},')
        lines.append(f'        "domain_id": {escape_str(r.get("domain_id") or "")},')
        lines.append(f'        "rule_level": {escape_str(r.get("rule_level") or "theorem")},')
        lines.append(f'        "if_condition": {escape_str(r.get("if_condition") or "")},')
        lines.append(f'        "then_conclusion": {escape_str(r.get("then_conclusion") or "")},')
        lines.append(f'        "exceptions": {escape_str(r.get("exceptions") or "")},')
        lines.append(f'        "credibility": {escape_str(cred)},')
        lines.append(f'        "v10_rule_id": {escape_str(r.get("rule_id") or "")},')
        lines.append("    },")
    lines.append("]")
    lines.append("")

    # ── 导入函数 ──
    lines.append("")
    lines.append("def seed_v10_data(db):")
    lines.append('    """导入 V10 种子数据到 OOE 数据库（先查后插，可重复执行）"""')
    lines.append("    from app.models.kg_nodes import KgNode")
    lines.append("    from app.models.kg_edges import KgEdge")
    lines.append("    from app.models.knowledge_blocks import KnowledgeBlock")
    lines.append("    from app.models.derived_params import DerivedParam")
    lines.append("    from app.models.kg_rules import KgRule")
    lines.append("")
    lines.append("    v10_to_oo = {}  # v10_node_id → ooe id")
    lines.append("")
    lines.append("    # ── 导入 axioms ──")
    lines.append("    for a in V10_AXIOMS:")
    lines.append("        existing = db.query(KgNode).filter(")
    lines.append("            KgNode.label == a['label'],")
    lines.append("            KgNode.node_type == 'axiom',")
    lines.append("        ).first()")
    lines.append("        if existing:")
    lines.append("            v10_to_oo[a['v10_node_id']] = existing.id")
    lines.append("            continue")
    lines.append("        node = KgNode(")
    lines.append("            label=a['label'],")
    lines.append("            node_type='axiom',")
    lines.append("            definition=a['definition'],")
    lines.append("            domain_id=a['domain_id'],")
    lines.append("            cluster_id=a.get('cluster_id'),")
    lines.append("            legal_ref=a.get('legal_ref'),")
    lines.append("            element_type=a.get('element_type'),")
    lines.append("            source_batch_id=SOURCE_BATCH,")
    lines.append("            created_at=NOW,")
    lines.append("            updated_at=NOW,")
    lines.append("        )")
    lines.append("        db.add(node)")
    lines.append("        db.flush()")
    lines.append("        v10_to_oo[a['v10_node_id']] = node.id")
    lines.append("")
    lines.append("    # ── 导入 theorems ──")
    lines.append("    for t in V10_THEOREMS:")
    lines.append("        existing = db.query(KgNode).filter(")
    lines.append("            KgNode.label == t['label'],")
    lines.append("            KgNode.node_type == 'theorem',")
    lines.append("        ).first()")
    lines.append("        if existing:")
    lines.append("            v10_to_oo[t['v10_node_id']] = existing.id")
    lines.append("            continue")
    lines.append("        node = KgNode(")
    lines.append("            label=t['label'],")
    lines.append("            node_type='theorem',")
    lines.append("            definition=t['definition'],")
    lines.append("            domain_id=t['domain_id'],")
    lines.append("            cluster_id=t.get('cluster_id'),")
    lines.append("            element_type=t.get('element_type'),")
    lines.append("            source_batch_id=SOURCE_BATCH,")
    lines.append("            created_at=NOW,")
    lines.append("            updated_at=NOW,")
    lines.append("        )")
    lines.append("        db.add(node)")
    lines.append("        db.flush()")
    lines.append("        v10_to_oo[t['v10_node_id']] = node.id")
    lines.append("")
    lines.append("    # ── 导入 edges ──")
    lines.append("    edge_count = 0")
    lines.append("    for e in V10_EDGES:")
    lines.append("        src = v10_to_oo.get(e['from_v10_id'])")
    lines.append("        tgt = v10_to_oo.get(e['to_v10_id'])")
    lines.append("        if not src or not tgt:")
    lines.append("            continue")
    lines.append("        existing = db.query(KgEdge).filter(")
    lines.append("            KgEdge.source_id == src,")
    lines.append("            KgEdge.target_id == tgt,")
    lines.append("            KgEdge.edge_type == e['relation_type'],")
    lines.append("        ).first()")
    lines.append("        if existing:")
    lines.append("            continue")
    lines.append("        db.add(KgEdge(")
    lines.append("            source_id=src,")
    lines.append("            target_id=tgt,")
    lines.append("            edge_type=e['relation_type'],")
    lines.append("            confidence=1.0,")
    lines.append("            source_batch_id=SOURCE_BATCH,")
    lines.append("            created_at=NOW,")
    lines.append("            updated_at=NOW,")
    lines.append("        ))")
    lines.append("        edge_count += 1")
    lines.append("")
    lines.append("    # ── 导入 blocks ──")
    lines.append("    block_count = 0")
    lines.append("    for b in V10_BLOCKS:")
    lines.append("        existing = db.query(KnowledgeBlock).filter(")
    lines.append("            KnowledgeBlock.title == b['title'],")
    lines.append("        ).first()")
    lines.append("        if existing:")
    lines.append("            continue")
    lines.append("        db.add(KnowledgeBlock(")
    lines.append("            title=b['title'],")
    lines.append("            block_type=b['block_type'],")
    lines.append("            content=b['content'],")
    lines.append("            domain_id=b.get('domain_id', ''),")
    lines.append("            cluster_id=b.get('cluster_id'),")
    lines.append("            credibility=b.get('credibility', 'corollary'),")
    lines.append("            quality_score=4.0,")
    lines.append("            source_batch_id=SOURCE_BATCH,")
    lines.append("            created_at=NOW,")
    lines.append("            updated_at=NOW,")
    lines.append("        ))")
    lines.append("        block_count += 1")
    lines.append("")
    lines.append("    # ── 导入 params ──")
    lines.append("    param_count = 0")
    lines.append("    for p in V10_PARAMS:")
    lines.append("        existing = db.query(DerivedParam).filter(")
    lines.append("            DerivedParam.name == p['name'],")
    lines.append("        ).first()")
    lines.append("        if existing:")
    lines.append("            continue")
    lines.append("        db.add(DerivedParam(")
    lines.append("            name=p['name'],")
    lines.append("            value=float(p['value']) if p.get('value') and p['value'].replace('.','').replace('-','').isdigit() else None,")
    lines.append("            unit=p.get('unit', ''),")
    lines.append("            description=p.get('description', ''),")
    lines.append("            effective_period=None,")
    lines.append("            source_batch_id=SOURCE_BATCH,")
    lines.append("            created_at=NOW,")
    lines.append("            updated_at=NOW,")
    lines.append("        ))")
    lines.append("        param_count += 1")
    lines.append("")
    lines.append("    # ── 导入 rules ──")
    lines.append("    rule_count = 0")
    lines.append("    for r in V10_RULES:")
    lines.append("        existing = db.query(KgRule).filter(")
    lines.append("            KgRule.name == r['name'],")
    lines.append("        ).first()")
    lines.append("        if existing:")
    lines.append("            continue")
    lines.append("        db.add(KgRule(")
    lines.append("            name=r['name'],")
    lines.append("            description=f\"IF {r.get('if_condition', '')[:100]} THEN {r.get('then_conclusion', '')[:100]}\",")
    lines.append("            rule_type='condition',")
    lines.append("            if_condition=r.get('if_condition', '{}'),")
    lines.append("            then_conclusion=r.get('then_conclusion', '{}'),")
    lines.append("            domain_id=r.get('domain_id', ''),")
    lines.append("            priority=5,")
    lines.append("            source_batch_id=SOURCE_BATCH,")
    lines.append("            created_at=NOW,")
    lines.append("            updated_at=NOW,")
    lines.append("        ))")
    lines.append("        rule_count += 1")
    lines.append("")
    lines.append("    db.flush()")
    lines.append("    import logging")
    lines.append("    logger = logging.getLogger(__name__)")
    lines.append("    logger.info(")
    lines.append("        f'V10 seed: {len(V10_AXIOMS)} axioms, {len(V10_THEOREMS)} theorems, '")
    lines.append("        f'{edge_count} edges, {block_count} blocks, {param_count} params, {rule_count} rules'")
    lines.append("    )")
    lines.append("")

    return "\n".join(lines)


def main():
    conn = connect()
    if conn is None:
        # 降级：生成空数据文件
        print("⚠ V10 数据库不可用，生成空占位文件")
        content = '''"""V10 种子数据 — 占位（V10 数据库不可用）"""
V10_AXIOMS = []
V10_THEOREMS = []
V10_EDGES = []
V10_BLOCKS = []
V10_PARAMS = []
V10_RULES = []

def seed_v10_data(db):
    """V10 数据不可用，跳过导入"""
    pass
'''
        OUTPUT.write_text(content, encoding="utf-8")
        print(f"✓ 占位文件: {OUTPUT}")
        return

    try:
        print("📦 开始提取 V10 种子数据...")
        axioms = extract_axioms(conn)
        axiom_ids = [a["node_id"] for a in axioms]

        theorems = extract_theorems(conn, max_per_domain=15, max_total=200)
        all_ids = axiom_ids + [t["node_id"] for t in theorems]

        edges = extract_edges(conn, all_ids)
        blocks = extract_blocks(conn, all_ids)
        params = extract_params(conn)
        rules = extract_rules(conn)

        code = generate_python(axioms, theorems, edges, blocks, params, rules)
        OUTPUT.write_text(code, encoding="utf-8")
        print(f"✓ 输出: {OUTPUT} ({len(code)} 字符)")
        print(f"  统计: {len(axioms)} axioms + {len(theorems)} theorems + {len(edges)} edges")
        print(f"        {len(blocks)} blocks + {len(params)} params + {len(rules)} rules")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
