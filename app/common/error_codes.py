"""统一错误码体系 — 9 类错误码

所有 API 异常通过 AppException 抛出，前端根据 code 做统一处理。
"""

from enum import Enum


class ErrorCategory(str, Enum):
    AUTH = "AUTH"               # 认证/授权
    USER = "USER"               # 用户操作
    ENTITY = "ENTITY"           # 实体操作（CRUD）
    RELATION = "RELATION"       # 关系操作
    STAGING = "STAGING"         # 暂存/发布门禁
    REASONING = "REASONING"     # 推理引擎
    CALCULATOR = "CALCULATOR"   # 计算器沙箱
    LLM = "LLM"                 # LLM 调用
    SYSTEM = "SYSTEM"           # 系统级错误


class AppException(Exception):
    """统一业务异常"""

    def __init__(self, category: ErrorCategory, code: str, message: str, detail: dict | None = None):
        self.category = category
        self.code = code
        self.message = message
        self.detail = detail or {}
        super().__init__(message)


# ── 认证/授权 ──────────────────────────────

def invalid_token() -> AppException:
    return AppException(ErrorCategory.AUTH, "AUTH_001", "Token 无效或已过期")


def insufficient_permission() -> AppException:
    return AppException(ErrorCategory.AUTH, "AUTH_002", "权限不足")


# ── 用户 ──────────────────────────────────

def user_not_found(user_id: str = "") -> AppException:
    return AppException(ErrorCategory.USER, "USER_001", f"用户不存在: {user_id}")


# ── 实体 ──────────────────────────────────

def entity_not_found(entity_id: str) -> AppException:
    return AppException(ErrorCategory.ENTITY, "ENTITY_001", f"实体不存在: {entity_id}")


def entity_type_invalid(entity_type: str) -> AppException:
    return AppException(ErrorCategory.ENTITY, "ENTITY_002", f"实体类型无效: {entity_type}", {"valid_types": "见 TBox Schema"})


def duplicate_entity(name: str) -> AppException:
    return AppException(ErrorCategory.ENTITY, "ENTITY_003", f"实体已存在: {name}")


# ── 关系 ──────────────────────────────────

def relation_invalid(edge_type: str) -> AppException:
    return AppException(ErrorCategory.RELATION, "REL_001", f"关系类型无效: {edge_type}")


def relation_endpoint_missing(node_id: str) -> AppException:
    return AppException(ErrorCategory.RELATION, "REL_002", f"关系端点不存在: {node_id}")


def evidence_required() -> AppException:
    return AppException(ErrorCategory.RELATION, "REL_003", "关系必须绑定证据（evidence_id）")


# ── 暂存门禁 ──────────────────────────────

def staging_gate_failed(violations: list[dict]) -> AppException:
    return AppException(ErrorCategory.STAGING, "STAGE_001", "暂存门禁不通过，批次已回滚", {"violations": violations})


def batch_not_found(batch_id: str) -> AppException:
    return AppException(ErrorCategory.STAGING, "STAGE_002", f"暂存批次不存在: {batch_id}")


# ── 推理 ──────────────────────────────────

def reasoning_contradiction(node_a: str, node_b: str) -> AppException:
    return AppException(ErrorCategory.REASONING, "REASON_001", f"公理矛盾: {node_a} vs {node_b}")


def rule_conflict(rule_a: str, rule_b: str) -> AppException:
    return AppException(ErrorCategory.REASONING, "REASON_002", f"规则冲突: {rule_a} vs {rule_b}", {"conflict_id": f"{rule_a}_{rule_b}"})


def golden_set_blocked(score: float) -> AppException:
    return AppException(ErrorCategory.REASONING, "REASON_003", f"Golden Set 回归分数不足 (当前: {score}, 阈值: 80)")


# ── 计算器 ────────────────────────────────

def calculator_rejected(expression: str, reason: str) -> AppException:
    return AppException(ErrorCategory.CALCULATOR, "CALC_001", f"计算表达式被拒绝: {reason}", {"expression": expression})


def calculator_timeout(expression: str) -> AppException:
    return AppException(ErrorCategory.CALCULATOR, "CALC_002", f"计算超时 (>100ms): {expression}")


# ── LLM ───────────────────────────────────

def llm_timeout(provider: str) -> AppException:
    return AppException(ErrorCategory.LLM, "LLM_001", f"LLM 调用超时: {provider}")


def llm_parse_error(provider: str) -> AppException:
    return AppException(ErrorCategory.LLM, "LLM_002", f"LLM 返回 JSON 解析失败: {provider}")


def llm_unavailable() -> AppException:
    return AppException(ErrorCategory.LLM, "LLM_003", "所有 LLM 提供方均不可用，请稍后重试")


# ── 系统 ──────────────────────────────────

def system_error(message: str) -> AppException:
    return AppException(ErrorCategory.SYSTEM, "SYS_001", f"系统错误: {message}")


def service_unavailable(service: str) -> AppException:
    return AppException(ErrorCategory.SYSTEM, "SYS_002", f"服务不可用: {service}")
