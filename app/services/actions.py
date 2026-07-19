"""ActionService — 结构化行动 CRUD + 按规则查询"""

import json
import logging
from typing import Optional

from sqlalchemy.orm import Session

from app.models.actions import Action

logger = logging.getLogger(__name__)

ACTION_TYPES = [
    "declaration_adjustment",
    "tax_payment",
    "filing",
    "notification",
    "account_adjustment",
    "compliance_fix",
]

AUTHORITY_VALUES = ["auto", "accountant_confirm", "admin_approve"]


def _json_dumps(obj) -> str:
    return json.dumps(obj, ensure_ascii=False)


def _json_loads(s: Optional[str]) -> Optional[list]:
    if s is None:
        return None
    try:
        return json.loads(s)
    except (json.JSONDecodeError, TypeError):
        return None


def _action_to_dict(action: Action) -> dict:
    return {
        "id": action.id,
        "action_type": action.action_type,
        "trigger_rule_id": action.trigger_rule_id,
        "preconditions": _json_loads(action.preconditions),
        "steps": _json_loads(action.steps),
        "effects": _json_loads(action.effects),
        "deadline": action.deadline,
        "authority": action.authority,
        "evidence_required": _json_loads(action.evidence_required),
        "legal_basis_id": action.legal_basis_id,
        "source_batch_id": action.source_batch_id,
        "created_at": action.created_at.isoformat() if action.created_at else None,
        "updated_at": action.updated_at.isoformat() if action.updated_at else None,
    }


class ActionService:
    def __init__(self, db: Session):
        self.db = db

    def get_actions(
        self,
        action_type: Optional[str] = None,
        rule_id: Optional[int] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[dict]:
        q = self.db.query(Action)
        if action_type:
            q = q.filter(Action.action_type == action_type)
        if rule_id is not None:
            q = q.filter(Action.trigger_rule_id == rule_id)
        q = q.order_by(Action.id.desc()).offset(offset).limit(limit)
        return [_action_to_dict(a) for a in q.all()]

    def get_action(self, action_id: int) -> Optional[dict]:
        action = self.db.query(Action).filter(Action.id == action_id).first()
        if action is None:
            return None
        return _action_to_dict(action)

    def get_actions_for_rule(self, rule_id: int) -> list[dict]:
        actions = (
            self.db.query(Action)
            .filter(Action.trigger_rule_id == rule_id)
            .order_by(Action.id)
            .all()
        )
        return [_action_to_dict(a) for a in actions]

    def get_actions_by_type(self) -> dict[str, list[dict]]:
        actions = self.db.query(Action).order_by(Action.id).all()
        result = {t: [] for t in ACTION_TYPES}
        for a in actions:
            if a.action_type in result:
                result[a.action_type].append(_action_to_dict(a))
        return result

    def create_action(self, data: dict) -> dict:
        if data.get("action_type") not in ACTION_TYPES:
            raise ValueError(f"无效的 action_type: {data.get('action_type')}，有效值: {ACTION_TYPES}")
        if data.get("authority") and data["authority"] not in AUTHORITY_VALUES:
            raise ValueError(f"无效的 authority: {data['authority']}，有效值: {AUTHORITY_VALUES}")
        if not data.get("steps"):
            raise ValueError("steps 为必填字段")

        action = Action(
            action_type=data["action_type"],
            trigger_rule_id=data.get("trigger_rule_id"),
            preconditions=_json_dumps(data.get("preconditions")) if data.get("preconditions") else None,
            steps=_json_dumps(data["steps"]),
            effects=_json_dumps(data.get("effects")) if data.get("effects") else None,
            deadline=data.get("deadline"),
            authority=data.get("authority", "accountant_confirm"),
            evidence_required=_json_dumps(data.get("evidence_required")) if data.get("evidence_required") else None,
            legal_basis_id=data.get("legal_basis_id"),
            source_batch_id=data.get("source_batch_id"),
        )
        self.db.add(action)
        self.db.commit()
        self.db.refresh(action)
        logger.info("创建 Action id=%d type=%s", action.id, action.action_type)
        return _action_to_dict(action)

    def update_action(self, action_id: int, data: dict) -> Optional[dict]:
        action = self.db.query(Action).filter(Action.id == action_id).first()
        if action is None:
            return None

        for field in ("action_type", "deadline", "authority", "trigger_rule_id", "legal_basis_id", "source_batch_id"):
            if field in data and data[field] is not None:
                setattr(action, field, data[field])

        for json_field in ("preconditions", "steps", "effects", "evidence_required"):
            if json_field in data:
                setattr(action, json_field, _json_dumps(data[json_field]) if data[json_field] else None)

        self.db.commit()
        self.db.refresh(action)
        return _action_to_dict(action)

    def delete_action(self, action_id: int) -> bool:
        action = self.db.query(Action).filter(Action.id == action_id).first()
        if action is None:
            return False
        self.db.delete(action)
        self.db.commit()
        logger.info("删除 Action id=%d", action_id)
        return True
