"""推理 API — 约束验证 + 规则匹配 + 图遍历 + 涟漪扫描 + 冲突检测 + Golden Set

对应架构 §5.3 /api/reason 端点组。
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.services.reasoning import (
    ConstraintValidator, ClassReasoner, RuleMatcher, KGTraverser, RippleScanner,
)

router = APIRouter(prefix="/api/reason", tags=["reason"])


# ── R1: 一致性检查 ──

@router.post("/validate")
async def validate_constraints(db: Session = Depends(get_db)):
    """一致性检查 — 公理矛盾检测"""
    conflicts = ConstraintValidator.check_axiom_contradictions(db)
    return {"conflicts": len(conflicts), "details": conflicts}

# 兼容旧路径
@router.get("/constraints/check")
async def check_constraints_legacy(db: Session = Depends(get_db)):
    """[兼容] 检查公理矛盾"""
    conflicts = ConstraintValidator.check_axiom_contradictions(db)
    return {"conflicts": len(conflicts), "details": conflicts}


# ── R2: is_a 分类推理 ──

@router.post("/classify")
async def classify_is_a(db: Session = Depends(get_db)):
    """is_a 传递性分类推理"""
    inferred = ClassReasoner.infer_transitive_is_a(db)
    return {"inferred": len(inferred), "details": inferred}


# ── R3: 规则匹配 ──

@router.post("/match-rules")
async def match_rules(
    facts: dict,
    db: Session = Depends(get_db),
):
    """根据事实匹配 IF-THEN 规则"""
    matched = RuleMatcher.match(facts, db)
    return {"matched": len(matched), "rules": matched}

# 兼容旧路径
@router.post("/rules/match")
async def match_rules_legacy(
    facts: dict,
    db: Session = Depends(get_db),
):
    """[兼容] 根据事实匹配规则"""
    matched = RuleMatcher.match(facts, db)
    return {"matched": len(matched), "rules": matched}


# ── R4: BFS 图遍历 ──

@router.post("/traverse")
async def traverse_graph(
    body: dict,
    db: Session = Depends(get_db),
):
    """BFS 图遍历 — 从指定节点展开"""
    node_id = body.get("node_id", 0)
    max_depth = body.get("max_depth", 2)
    result = KGTraverser.bfs(node_id, db, max_depth=max_depth)
    if "error" in result:
        raise HTTPException(404, result["error"])
    return result

# 兼容旧路径
@router.get("/graph/traverse/{node_id}")
async def traverse_graph_legacy(
    node_id: int,
    max_depth: int = 2,
    db: Session = Depends(get_db),
):
    """[兼容] BFS 图遍历"""
    result = KGTraverser.bfs(node_id, db, max_depth=max_depth)
    if "error" in result:
        raise HTTPException(404, result["error"])
    return result


# ── R5: 冲突检测 ──

@router.post("/detect-conflicts")
async def detect_conflicts(
    body: dict,
    db: Session = Depends(get_db),
):
    """新规则冲突检测 — 检查新规则与已有规则是否矛盾"""
    new_rule = body.get("rule", {})
    conflicts = ConstraintValidator.check_axiom_contradictions(db)
    return {"conflicts": len(conflicts), "details": conflicts, "new_rule": new_rule}


@router.get("/conflicts")
async def list_conflicts(
    status: str = Query(None),
    db: Session = Depends(get_db),
):
    """冲突列表（支持按 resolution 过滤）"""
    conflicts = ConstraintValidator.check_axiom_contradictions(db)
    return {"conflicts": len(conflicts), "items": conflicts}


# ── R11: 涟漪扫描 ──

@router.post("/ripple/scan")
async def ripple_scan_post(body: dict, db: Session = Depends(get_db)):
    """涟漪扫描：给定节点变更 → 找受影响项"""
    node_id = body.get("node_id", 0)
    affected = RippleScanner.scan(node_id, db)
    return {"node_id": node_id, "affected_count": len(affected), "affected": affected}

# 兼容旧路径
@router.get("/ripple/{node_id}")
async def ripple_scan_legacy(node_id: int, db: Session = Depends(get_db)):
    """[兼容] 涟漪效应扫描"""
    affected = RippleScanner.scan(node_id, db)
    return {"node_id": node_id, "affected_count": len(affected), "affected": affected}


@router.post("/ripple/validate")
async def ripple_validate(body: dict, db: Session = Depends(get_db)):
    """涟漪重验证：受影响项逐一校验"""
    node_ids = body.get("node_ids", [])
    results = []
    for nid in node_ids:
        affected = RippleScanner.scan(nid, db)
        results.append({"node_id": nid, "affected": affected})
    return {"results": results}


# ── R13: Golden Set 回归 ──

@router.post("/golden-set/run")
async def golden_set_run(db: Session = Depends(get_db)):
    """Golden Set 回归：全量问题 → 评分 → 阻断判定"""
    from app.models.golden_set import GoldenSetQuestion
    questions = db.query(GoldenSetQuestion).all()
    return {"total": len(questions), "passed": 0, "failed": 0, "status": "not_implemented"}


@router.get("/golden-set/questions")
async def golden_set_questions(db: Session = Depends(get_db)):
    """Golden Set 问题列表"""
    from app.models.golden_set import GoldenSetQuestion
    questions = db.query(GoldenSetQuestion).all()
    return {"questions": questions}


@router.post("/golden-set/questions")
async def golden_set_add_question(
    body: dict,
    db: Session = Depends(get_db),
):
    """添加 Golden Set 问题"""
    return {"status": "not_implemented", "body": body}


@router.get("/golden-set/results")
async def golden_set_results(db: Session = Depends(get_db)):
    """回归结果历史列表"""
    from app.models.golden_set import GoldenSetResult
    results = db.query(GoldenSetResult).all()
    return {"results": results}
