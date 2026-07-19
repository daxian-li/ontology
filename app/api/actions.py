"""Actions REST API — 结构化行动 CRUD"""

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db
from app.services.actions import ActionService

router = APIRouter(prefix="/api/actions", tags=["actions"])


def _svc(db: Session = Depends(get_db)) -> ActionService:
    return ActionService(db)


@router.get("")
async def list_actions(
    action_type: str | None = Query(None, description="按类型筛选"),
    rule_id: int | None = Query(None, description="按关联规则ID筛选"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    svc: ActionService = Depends(_svc),
):
    """获取 Action 列表，支持按类型和规则筛选"""
    actions = svc.get_actions(action_type=action_type, rule_id=rule_id, limit=limit, offset=offset)
    return {"success": True, "data": actions}


@router.get("/by-type")
async def actions_by_type(svc: ActionService = Depends(_svc)):
    """按 action_type 分组返回"""
    return {"success": True, "data": svc.get_actions_by_type()}


@router.get("/for-rule/{rule_id}")
async def actions_for_rule(rule_id: int, svc: ActionService = Depends(_svc)):
    """获取指定规则关联的所有 Action"""
    actions = svc.get_actions_for_rule(rule_id)
    return {"success": True, "data": actions}


@router.get("/{action_id}")
async def get_action(action_id: int, svc: ActionService = Depends(_svc)):
    """获取单个 Action 详情"""
    action = svc.get_action(action_id)
    if action is None:
        raise HTTPException(status_code=404, detail="Action 不存在")
    return {"success": True, "data": action}


@router.post("")
async def create_action(data: dict, svc: ActionService = Depends(_svc)):
    """创建 Action"""
    try:
        action = svc.create_action(data)
        return {"success": True, "data": action}
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))


@router.put("/{action_id}")
async def update_action(action_id: int, data: dict, svc: ActionService = Depends(_svc)):
    """更新 Action"""
    action = svc.update_action(action_id, data)
    if action is None:
        raise HTTPException(status_code=404, detail="Action 不存在")
    return {"success": True, "data": action}


@router.delete("/{action_id}")
async def delete_action(action_id: int, svc: ActionService = Depends(_svc)):
    """删除 Action"""
    ok = svc.delete_action(action_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Action 不存在")
    return {"success": True, "data": None}
