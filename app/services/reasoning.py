"""推理服务 — 约束验证 + 规则匹配 + 图遍历 + BFS 涟漪

R1: ConstraintValidator — 一致性检查
R2: ClassReasoner — is_a 分类推理
R3: RuleMatcher — Rete-lite IF-THEN 匹配
R4: KGTraverser — BFS 2 跳展开
R5: ConflictDetector — 冲突检测
"""

import logging
from collections import deque
from typing import Optional

from sqlalchemy.orm import Session

from app.models.kg_nodes import KgNode
from app.models.kg_edges import KgEdge
from app.models.kg_rules import KgRule
from app.models.knowledge_blocks import KnowledgeBlock
from app.models.derived_params import DerivedParam

logger = logging.getLogger(__name__)

# BFS 核心边类型
BFS_EDGE_TYPES = {"derives_from", "constrains", "depends_on", "applies_to", "is_a", "relates_to"}


class ConstraintValidator:
    """R1: 一致性检查 — 公理矛盾检测"""

    @staticmethod
    def check_axiom_contradictions(db: Session) -> list[dict]:
        """检测两条 axiom 同主题但相反结论"""
        axioms = db.query(KgNode).filter(KgNode.node_type == "axiom").all()
        conflicts = []

        for i, a1 in enumerate(axioms):
            for a2 in axioms[i + 1:]:
                # 同域+关键词重叠 → 潜在冲突
                if a1.domain_id == a2.domain_id:
                    set1, set2 = set(a1.label), set(a2.label)
                    overlap = len(set1 & set2) / max(len(set1 | set2), 1)
                    if overlap > 0.5:
                        conflicts.append({
                            "node_a": a1.id, "node_b": a2.id,
                            "label_a": a1.label, "label_b": a2.label,
                            "overlap": round(overlap, 3),
                        })

        return conflicts


class ClassReasoner:
    """R2: is_a 传递性分类推理"""

    @staticmethod
    def infer_transitive_is_a(db: Session) -> list[dict]:
        """is_a 传递推理: A is_a B ∧ B is_a C → A is_a C"""
        edges = db.query(KgEdge).filter(
            KgEdge.edge_type == "is_a"
        ).all()

        # 构建有向图
        graph: dict[int, set[int]] = {}
        for e in edges:
            if e.source_id not in graph:
                graph[e.source_id] = set()
            graph[e.source_id].add(e.target_id)

        # Floyd-Warshall 传递闭包
        inferred = []
        nodes = list(graph.keys())
        for k in nodes:
            for i in nodes:
                if k in graph.get(i, set()):
                    for j in graph.get(k, set()):
                        if j not in graph.get(i, set()):
                            graph[i].add(j)
                            inferred.append({"source": i, "target": j, "via": k})

        return inferred


class RuleMatcher:
    """R3: Rete-lite IF-THEN 规则匹配"""

    @staticmethod
    def match(facts: dict, db: Session) -> list[dict]:
        """根据输入事实匹配规则

        Args:
            facts: {"entity_type": "...", "amount": 100000, "taxpayer_type": "general", ...}
        """
        rules = db.query(KgRule).filter(KgRule.rule_type.in_(["condition", "limit", "calculation"])).all()
        matched = []

        for rule in rules:
            # 简化匹配：检查规则名称和描述与事实的相关性
            score = RuleMatcher._rule_relevance(rule, facts)
            if score > 0:
                matched.append({
                    "rule_id": rule.id,
                    "name": rule.name,
                    "description": rule.description,
                    "rule_type": rule.rule_type,
                    "priority": rule.priority,
                    "relevance_score": score,
                })

        matched.sort(key=lambda x: (x["priority"], x["relevance_score"]), reverse=True)
        return matched

    @staticmethod
    def _rule_relevance(rule: KgRule, facts: dict) -> float:
        """计算规则与事实的相关性"""
        desc = (rule.name + " " + (rule.description or "")).lower()
        score = 0.0
        for key, value in facts.items():
            if key in desc or str(value).lower() in desc:
                score += 0.2
        return min(score, 1.0)


class KGTraverser:
    """R4: BFS 图遍历 — 沿核心边 2 跳展开"""

    @staticmethod
    def bfs(start_node_id: int, db: Session, max_depth: int = 2) -> dict:
        """从起始节点 BFS 遍历，收集参数+规则"""
        start_node = db.query(KgNode).filter(KgNode.id == start_node_id).first()
        if not start_node:
            return {"error": f"节点 {start_node_id} 不存在"}

        visited: set[int] = set()
        queue = deque([(start_node_id, 0)])
        nodes_found = []
        edges_found = []

        while queue:
            node_id, depth = queue.popleft()
            if node_id in visited or depth > max_depth:
                continue
            visited.add(node_id)

            node = db.query(KgNode).filter(KgNode.id == node_id).first()
            if node:
                nodes_found.append({
                    "id": node.id, "label": node.label,
                    "node_type": node.node_type, "depth": depth,
                })

            if depth < max_depth:
                out_edges = db.query(KgEdge).filter(
                    KgEdge.source_id == node_id,
                    KgEdge.edge_type.in_(BFS_EDGE_TYPES),
                ).all()
                for e in out_edges:
                    edges_found.append({
                        "id": e.id, "source": e.source_id,
                        "target": e.target_id, "edge_type": e.edge_type,
                    })
                    queue.append((e.target_id, depth + 1))

        # 收集关联参数
        domain = start_node.domain_id
        params = db.query(DerivedParam).filter(
            DerivedParam.description.contains(domain)
        ).limit(10).all() if domain else []

        return {
            "start_node": start_node_id,
            "nodes": nodes_found,
            "edges": edges_found,
            "params": [{"name": p.name, "value": p.value, "unit": p.unit} for p in params],
        }


class RippleScanner:
    """涟漪效应扫描 — 定理变更后追溯受影响项"""

    @staticmethod
    def scan(changed_node_id: int, db: Session) -> list[dict]:
        """反向 BFS：谁依赖我？"""
        affected = []

        # 查找所有指向变更节点的边（谁引用了它）
        incoming = db.query(KgEdge).filter(
            KgEdge.target_id == changed_node_id,
            KgEdge.edge_type.in_({"derives_from", "depends_on", "relates_to"}),
        ).all()

        for e in incoming:
            source_node = db.query(KgNode).filter(KgNode.id == e.source_id).first()
            if source_node:
                affected.append({
                    "affected_node_id": e.source_id,
                    "affected_label": source_node.label,
                    "via_edge": e.edge_type,
                    "reason": f"依赖被修改的节点 {changed_node_id}",
                })

        return affected
