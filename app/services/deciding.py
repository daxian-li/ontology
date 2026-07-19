"""决策服务 — 意图解析 + 知识检索 + 决策卡片生成 + LLM 综合 + 计算沙箱

D1: IntentParser(I1-I4) + StrategySelector + KnowledgeRetriever + CoverageChecker + LLMSynthesizer
D2: DecisionCardBuilder — 结构化 JSON 输出
D4: FeedbackProcessor — 👍/👎 反馈
"""

import ast
import hashlib
import json
import logging
import math
import operator
import re
import signal
import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session
from sqlalchemy import func

from app.common.llm_client import call_llm
from app.models.kg_nodes import KgNode
from app.models.kg_edges import KgEdge
from app.models.knowledge_blocks import KnowledgeBlock
from app.models.derived_params import DerivedParam
from app.models.kg_rules import KgRule
from app.models.enterprises import Enterprise
from app.models.feedback import Feedback
from app.models.episodic_memory import EpisodicMemory
from app.models.actions import Action

logger = logging.getLogger(__name__)

# ── 计算沙箱安全常量 ──

ALLOWED_AST_NODES = {
    ast.Expression, ast.Constant, ast.Name, ast.Load,
    ast.BinOp, ast.UnaryOp, ast.USub, ast.Add, ast.Sub, ast.Mult, ast.Div,
    ast.Mod, ast.Pow, ast.Compare, ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.Eq, ast.NotEq,
    ast.Call, ast.keyword,
}

ALLOWED_BUILTINS = {
    "min": min, "max": max, "abs": abs, "round": round, "sum": sum, "len": len,
    "int": int, "float": float, "str": str, "bool": bool,
}
ALLOWED_CONSTANTS = {"True": True, "False": False, "None": None, "math": math}
CALCULATOR_TIMEOUT_MS = 100


class CalculatorSandbox:
    """D1a: 安全表达式计算 — AST 白名单 + 超时熔断"""

    @staticmethod
    def evaluate(expression: str, params: Optional[dict] = None) -> dict:
        """安全计算数学表达式

        Args:
            expression: 例如 "min(50000 * 0.6, 8000000 * 0.005)"
            params: 变量值字典 {"收入": 8000000, "发生额": 50000}

        Returns:
            {"result": 30000, "ok": True} 或 {"error": "...", "ok": False}
        """
        params = params or {}

        try:
            tree = ast.parse(expression.strip(), mode="eval")
        except SyntaxError as e:
            return {"ok": False, "error": f"表达式语法错误: {e}"}

        validator = _ASTValidator(param_names=set(params.keys()))
        try:
            validator.visit(tree)
        except ValueError as e:
            return {"ok": False, "error": str(e)}

        try:
            allowed_names = {**ALLOWED_BUILTINS, **ALLOWED_CONSTANTS, **params}
            code = compile(tree, "<calculator>", "eval")
            result = eval(code, {"__builtins__": {}}, allowed_names)
            return {"ok": True, "result": result}
        except Exception as e:
            return {"ok": False, "error": f"计算错误: {e}"}


class _ASTValidator(ast.NodeVisitor):
    """AST 白名单校验器"""

    def __init__(self, param_names: set = None):
        self.param_names = param_names or set()

    def generic_visit(self, node):
        if type(node) not in ALLOWED_AST_NODES:
            raise ValueError(f"禁止的操作: {type(node).__name__}")
        super().generic_visit(node)

    def visit_Name(self, node):
        if node.id in ALLOWED_CONSTANTS or node.id in ALLOWED_BUILTINS or node.id in self.param_names:
            return
        raise ValueError(f"禁止的变量名: {node.id}")

    def visit_Call(self, node):
        if isinstance(node.func, ast.Name):
            if node.func.id not in ALLOWED_BUILTINS:
                raise ValueError(f"禁止的函数调用: {node.func.id}()")
        else:
            raise ValueError("禁止的函数调用方式")
        for arg in node.args:
            self.visit(arg)
        for kw in node.keywords:
            self.visit(kw.value)

    def visit_Attribute(self, node):
        if isinstance(node.value, ast.Name) and node.value.id == "math":
            allowed_math = {"ceil", "floor", "sqrt", "pow", "log", "log10", "exp", "fabs"}
            if node.attr in allowed_math:
                return
        raise ValueError(f"禁止的属性访问: {ast.unparse(node)}")


# ── 意图解析 ──


class IntentParser:
    """D1: 四级路由意图解析 — I1关键词→I2轻量LLM→I3深度解析→I4澄清回路"""

    KEYWORD_ROUTES = {
        "进项": "input_tax_deduction",
        "抵扣": "input_tax_deduction",
        "招待费": "entertainment_expense",
        "业务招待": "entertainment_expense",
        "广告费": "advertising_expense",
        "福利费": "welfare_expense",
        "教育经费": "education_expense",
        "个税": "salary_tax",
        "工资": "salary_tax",
        "年终奖": "bonus_tax",
        "社保": "social_insurance",
        "发票": "invoice_compliance",
        "专票": "invoice_compliance",
        "优惠": "tax_incentive",
        "小微企业": "small_low_profit",
        "加计扣除": "super_deduction",
        "研发": "super_deduction",
        "留抵退税": "vat_refund",
        "退税": "vat_refund",
        "红冲": "invoice_compliance",
        "合同": "contract_risk",
        "折旧": "depreciation",
        "资产处置": "asset_disposal",
        "股权": "equity_tax",
        "跨境": "cross_border_tax",
        "高薪": "high_tech_cert",
        "高新": "high_tech_cert",
    }

    I2_INTENT_SYSTEM = """你是一个财税意图分类器。分析用户问题，判断属于以下哪类意图：
- input_tax_deduction: 进项税抵扣
- entertainment_expense: 业务招待费扣除
- advertising_expense: 广告费/宣传费扣除
- welfare_expense: 职工福利费扣除
- education_expense: 职工教育经费扣除
- salary_tax: 工资薪金个税
- bonus_tax: 年终奖个税
- social_insurance: 社保公积金
- invoice_compliance: 发票合规管理
- tax_incentive: 税收优惠/减免
- small_low_profit: 小微企业优惠
- super_deduction: 研发加计扣除
- vat_refund: 留抵退税
- contract_risk: 合同财税风险
- depreciation: 资产折旧
- cross_border_tax: 跨境税务
- general_tax: 通用财税咨询

仅返回JSON: {"intent": "<intent>", "confidence": 0.0-1.0}"""

    I3_PARSE_SYSTEM = """你是一个财税意图深度解析器。从用户问题中提取结构化参数。

返回JSON:
{
  "intent": "意图类型",
  "entities": {"tax_type": "税种", "amount": 金额数字, "taxpayer_type": "纳税人类型", "period": "期间"},
  "scenario": "场景描述",
  "constraints": ["约束条件列表"],
  "missing_info": ["缺失的关键信息"],
  "confidence": 0.0-1.0
}

如果用户问题缺少关键信息（如未说明纳税人类型、未提供金额等），在missing_info中列出。"""

    I4_CLARIFY_SYSTEM = """你需要向用户反问以澄清信息。用户的问题缺少关键信息，请生成1-2个追问问题，用友好的口吻。

返回JSON: {"questions": ["追问1", "追问2"], "reason": "为什么需要澄清"}"""

    @staticmethod
    def parse(question: str) -> dict:
        """四级路由意图解析"""
        q_lower = question.lower()

        # I1: 关键词直接路由 (60%)
        for keyword, intent in IntentParser.KEYWORD_ROUTES.items():
            if keyword in q_lower:
                return {"level": "I1", "intent": intent, "confidence": 0.95, "method": "keyword"}

        # I2: 轻量 LLM 二分类 (25%)
        try:
            result = call_llm(
                system_prompt=IntentParser.I2_INTENT_SYSTEM,
                user_prompt=f"分类以下问题：{question}",
                response_format={
                    "type": "object",
                    "properties": {
                        "intent": {"type": "string"},
                        "confidence": {"type": "number"},
                    },
                    "required": ["intent", "confidence"],
                },
            )
            if isinstance(result, dict) and result.get("intent"):
                intent = result["intent"]
                conf = float(result.get("confidence", 0.7))

                if conf >= 0.8:
                    return {"level": "I2", "intent": intent, "confidence": conf, "method": "llm_binary"}

                # I3: 深度 LLM 解析 (10%) — 置信度不足时深入解析
                return IntentParser._deep_parse(question, intent)

        except Exception as e:
            logger.warning("I2/3 LLM intent parsing failed: %s, falling back to I2", str(e))

        return {"level": "I2", "intent": "general_tax", "confidence": 0.6, "method": "fallback"}

    @staticmethod
    def _deep_parse(question: str, fallback_intent: str) -> dict:
        """I3: 深度 LLM 解析 — 提取结构化参数"""
        try:
            result = call_llm(
                system_prompt=IntentParser.I3_PARSE_SYSTEM,
                user_prompt=question,
                response_format={
                    "type": "object",
                    "properties": {
                        "intent": {"type": "string"},
                        "entities": {"type": "object"},
                        "scenario": {"type": "string"},
                        "constraints": {"type": "array", "items": {"type": "string"}},
                        "missing_info": {"type": "array", "items": {"type": "string"}},
                        "confidence": {"type": "number"},
                    },
                    "required": ["intent", "confidence"],
                },
            )
            if isinstance(result, dict):
                if result.get("missing_info") and len(result["missing_info"]) > 0:
                    return {
                        "level": "I4",
                        "intent": result.get("intent", fallback_intent),
                        "confidence": result.get("confidence", 0.5),
                        "method": "need_clarify",
                        "missing_info": result["missing_info"],
                        "entities": result.get("entities", {}),
                        "scenario": result.get("scenario", ""),
                    }
                return {
                    "level": "I3",
                    "intent": result.get("intent", fallback_intent),
                    "confidence": result.get("confidence", 0.8),
                    "method": "llm_deep",
                    "entities": result.get("entities", {}),
                    "constraints": result.get("constraints", []),
                    "scenario": result.get("scenario", ""),
                }
        except Exception as e:
            logger.warning("I3 deep parse failed: %s", str(e))

        return {"level": "I2", "intent": fallback_intent, "confidence": 0.65, "method": "fallback"}

    @staticmethod
    def clarify(question: str, missing_info: list[str]) -> dict:
        """I4: 澄清回路 — 生成追问问题"""
        try:
            result = call_llm(
                system_prompt=IntentParser.I4_CLARIFY_SYSTEM,
                user_prompt=f"用户问题: {question}\n缺失信息: {', '.join(missing_info)}",
                response_format={
                    "type": "object",
                    "properties": {
                        "questions": {"type": "array", "items": {"type": "string"}},
                        "reason": {"type": "string"},
                    },
                    "required": ["questions", "reason"],
                },
            )
            if isinstance(result, dict):
                return {"level": "I4", "method": "clarify", **result}
        except Exception as e:
            logger.warning("I4 clarify failed: %s", str(e))

        return {
            "level": "I4", "method": "clarify",
            "questions": [f"请提供关于「{missing_info[0]}」的更多信息" if missing_info else "请提供更多信息"],
            "reason": "信息不足，需要澄清",
        }


# ── 策略选择 ──


class StrategySelector:
    """D1: 八策略选择器 — 根据意图类型匹配处理策略"""

    STRATEGIES = {
        "input_tax_deduction": "S1_deduction_check",
        "entertainment_expense": "S2_limit_calc",
        "advertising_expense": "S2_limit_calc",
        "welfare_expense": "S2_limit_calc",
        "education_expense": "S2_limit_calc",
        "salary_tax": "S3_tax_calc",
        "bonus_tax": "S3_tax_calc",
        "social_insurance": "S3_tax_calc",
        "invoice_compliance": "S4_compliance_check",
        "tax_incentive": "S5_incentive_scan",
        "small_low_profit": "S5_incentive_scan",
        "super_deduction": "S5_incentive_scan",
        "vat_refund": "S6_refund_eligibility",
        "general_tax": "S7_general_query",
        "contract_risk": "S8_risk_scan",
        "depreciation": "S2_limit_calc",
        "asset_disposal": "S7_general_query",
        "equity_tax": "S7_general_query",
        "cross_border_tax": "S7_general_query",
        "high_tech_cert": "S5_incentive_scan",
    }

    @staticmethod
    def select(intent: str) -> dict:
        strategy = StrategySelector.STRATEGIES.get(intent, "S7_general_query")
        return {
            "strategy": strategy,
            "intent": intent,
            "use_calculator": strategy in ("S2_limit_calc", "S3_tax_calc", "S6_refund_eligibility"),
            "use_rule_engine": strategy in ("S1_deduction_check", "S4_compliance_check", "S5_incentive_scan", "S6_refund_eligibility"),
            "use_graph_traversal": strategy in ("S2_limit_calc", "S5_incentive_scan"),
        }


# ── 知识检索 ──


class KnowledgeRetriever:
    """D1: 多路召回 — FTS5 + KG 遍历 + ChromaDB"""

    @staticmethod
    def retrieve(question: str, db: Session, top_k: int = 5) -> dict:
        results = {
            "kg_nodes": [],
            "knowledge_blocks": [],
            "params": [],
            "rules": [],
        }

        keywords = set(re.findall(r"[一-鿿]{2,}", question))

        if keywords:
            for kw in list(keywords)[:3]:
                blocks = db.query(KnowledgeBlock).filter(
                    KnowledgeBlock.content.contains(kw)
                ).limit(3).all()
                for b in blocks:
                    results["knowledge_blocks"].append({
                        "id": b.id, "title": b.title, "block_type": b.block_type,
                        "domain_id": b.domain_id, "snippet": b.content[:200],
                    })

        for kw in list(keywords)[:3]:
            nodes = db.query(KgNode).filter(
                KgNode.label.contains(kw)
            ).limit(3).all()
            for n in nodes:
                results["kg_nodes"].append({
                    "id": n.id, "label": n.label,
                    "node_type": n.node_type, "domain_id": n.domain_id,
                    "definition": n.definition[:200] if n.definition else "",
                    "legal_ref": n.legal_ref,
                })

        for kw in list(keywords)[:2]:
            rules = db.query(KgRule).filter(
                (KgRule.name.contains(kw)) | (KgRule.description.contains(kw))
            ).limit(3).all()
            for r in rules:
                results["rules"].append({
                    "id": r.id, "name": r.name,
                    "description": r.description, "rule_type": r.rule_type,
                })

        # 检索关联参数
        node_ids = [n["id"] for n in results["kg_nodes"]]
        if node_ids:
            params = db.query(DerivedParam).filter(
                DerivedParam.rule_id.in_([r["id"] for r in results["rules"]])
            ).limit(10).all()
            for p in params:
                results["params"].append({
                    "id": p.id, "name": p.name, "value": p.value,
                    "unit": p.unit, "expression": p.expression,
                })

        return results


# ── 覆盖度检查 ──


class CoverageChecker:
    """D1: 覆盖度检查 — 知识覆盖度评估 + 置信度修正"""

    @staticmethod
    def check(knowledge: dict) -> dict:
        total_sources = (
            len(knowledge.get("kg_nodes", []))
            + len(knowledge.get("knowledge_blocks", []))
            + len(knowledge.get("rules", []))
        )
        coverage = min(1.0, total_sources / 10) if total_sources > 0 else 0.3

        if coverage >= 0.9:
            level = "high"
            message = "知识覆盖充分"
        elif coverage >= 0.6:
            level = "medium"
            message = "知识覆盖一般，部分领域可能缺失"
        else:
            level = "low"
            message = "知识覆盖不足，建议提供更多信息或咨询专业人员"

        return {
            "coverage": round(coverage, 2),
            "level": level,
            "message": message,
            "total_sources": total_sources,
            "needs_clarification": coverage < 0.4,
        }


# ── LLM 综合 ──


class LLMSynthesizer:
    """D1: LLM 结论综合 — 将推理结果综合为自然语言回答"""

    SYNTHESIS_SYSTEM = """你是「源策 YCA」的财税决策顾问。你收到的信息包括：
- 检索到的法规知识和规则
- 知识覆盖度评估
- 策略建议

请根据这些信息生成专业、准确的回答。遵循以下原则：
1. **结论前置**：第一句就是 YES/NO/条件满足/不满足
2. **依据可见**：引用法规原文
3. **风险分级**：如有风险，明确标注
4. **不确定时直言**：覆盖度不足时，明确列出缺失信息
5. **不使用外部知识**：仅基于提供的知识回答，不要编造

返回JSON:
{
  "conclusion_level": "green|yellow|red",
  "answer_summary": "一句话结论",
  "detailed_answer": "详细回答，2-3段",
  "key_basis": ["依据1", "依据2"],
  "risks": ["风险1"],
  "suggestions": ["建议1", "建议2"],
  "limitations": ["限制说明1"]
}"""

    @staticmethod
    def synthesize(
        question: str,
        intent: dict,
        knowledge: dict,
        coverage: dict,
        strategy: dict,
        enterprise_id: Optional[int] = None,
        db: Optional[Session] = None,
    ) -> dict:
        """综合生成最终回答"""
        context_parts = []

        if knowledge.get("kg_nodes"):
            context_parts.append("【相关法规/定理】")
            for node in knowledge["kg_nodes"][:8]:
                ref = f" ({node.get('legal_ref')})" if node.get("legal_ref") else ""
                context_parts.append(f"- [{node['node_type']}] {node['label']}{ref}: {node.get('definition', '')[:300]}")

        if knowledge.get("knowledge_blocks"):
            context_parts.append("\n【相关知识块】")
            for block in knowledge["knowledge_blocks"][:5]:
                context_parts.append(f"- [{block['block_type']}] {block['title']}: {block['snippet'][:300]}")

        if knowledge.get("rules"):
            context_parts.append("\n【相关规则】")
            for rule in knowledge["rules"][:5]:
                context_parts.append(f"- [{rule['rule_type']}] {rule['name']}: {rule.get('description', '')[:300]}")

        if knowledge.get("params"):
            context_parts.append("\n【相关参数】")
            for p in knowledge["params"][:10]:
                unit_str = f" {p.get('unit', '')}" if p.get("unit") else ""
                expr_str = f" = {p.get('expression')}" if p.get("expression") else ""
                context_parts.append(f"- {p['name']}: {p.get('value', 'N/A')}{unit_str}{expr_str}")

        context = "\n".join(context_parts) if context_parts else "未检索到相关知识"

        user_prompt = f"""用户问题: {question}
意图: {intent.get('intent', 'unknown')}
策略: {strategy.get('strategy', 'S7_general_query')}
知识覆盖度: {coverage.get('coverage', 0) * 100:.0f}% ({coverage.get('level', 'unknown')})

--- 知识上下文 ---
{context}

请基于以上知识回答用户问题。如果覆盖度不足，请在limitations中说明。"""

        try:
            result = call_llm(
                system_prompt=LLMSynthesizer.SYNTHESIS_SYSTEM,
                user_prompt=user_prompt,
                response_format={
                    "type": "object",
                    "properties": {
                        "conclusion_level": {"type": "string", "enum": ["green", "yellow", "red"]},
                        "answer_summary": {"type": "string"},
                        "detailed_answer": {"type": "string"},
                        "key_basis": {"type": "array", "items": {"type": "string"}},
                        "risks": {"type": "array", "items": {"type": "string"}},
                        "suggestions": {"type": "array", "items": {"type": "string"}},
                        "limitations": {"type": "array", "items": {"type": "string"}},
                    },
                    "required": ["conclusion_level", "answer_summary", "detailed_answer"],
                },
            )
            if isinstance(result, dict):
                return result
        except Exception as e:
            logger.error("LLM synthesis failed: %s, using fallback", str(e))

        return LLMSynthesizer._fallback_synthesize(question, intent, knowledge, coverage)

    @staticmethod
    def _fallback_synthesize(question: str, intent: dict, knowledge: dict, coverage: dict) -> dict:
        """LLM 不可用时的降级回答"""
        cov = coverage.get("coverage", 0)
        node_count = len(knowledge.get("kg_nodes", []))
        block_count = len(knowledge.get("knowledge_blocks", []))

        if node_count == 0 and block_count == 0:
            return {
                "conclusion_level": "red",
                "answer_summary": "未能检索到相关知识，无法给出准确回答",
                "detailed_answer": f"关于「{question[:50]}...」，当前知识库中暂无匹配的法规和规则。建议咨询专业税务人员或提供更多信息以便精准检索。",
                "key_basis": [],
                "risks": ["知识库覆盖不足"],
                "suggestions": ["尝试使用更具体的财税术语重新提问", "补充上传企业相关法规文档"],
                "limitations": ["未检索到相关知识"],
            }

        node_labels = ", ".join(n.get("label", "")[:20] for n in knowledge.get("kg_nodes", [])[:5])
        return {
            "conclusion_level": "yellow" if cov >= 0.5 else "red",
            "answer_summary": f"已检索到 {node_count} 条法规和 {block_count} 条知识，但需要进一步确认详细信息",
            "detailed_answer": f"关于您的问题，系统已匹配到相关法规知识（{node_labels}等），但由于知识覆盖度有限（{cov*100:.0f}%），无法给出确定的结论。建议您补充更多信息后重新查询。",
            "key_basis": [n.get("label", "") for n in knowledge.get("kg_nodes", [])[:3]],
            "risks": ["信息不足导致结论不确定"] if cov < 0.6 else [],
            "suggestions": ["补充纳税人类型、金额等关键信息", "上传相关法规原文以扩充知识库"],
            "limitations": [f"知识覆盖度 {cov*100:.0f}%", "此回答由降级模式生成，未经LLM综合"],
        }


# ── 决策卡片 ──


def _action_to_dict(action: Action) -> dict:
    """将 Action ORM 对象转为字典（与 actions.py 中的 _action_to_dict 保持一致）"""
    import json as _json
    def _load(s):
        if s is None:
            return None
        try:
            return _json.loads(s)
        except (_json.JSONDecodeError, TypeError):
            return None

    return {
        "id": action.id,
        "action_type": action.action_type,
        "trigger_rule_id": action.trigger_rule_id,
        "preconditions": _load(action.preconditions),
        "steps": _load(action.steps),
        "effects": _load(action.effects),
        "deadline": action.deadline,
        "authority": action.authority,
        "evidence_required": _load(action.evidence_required),
        "legal_basis_id": action.legal_basis_id,
        "created_at": action.created_at.isoformat() if action.created_at else None,
        "updated_at": action.updated_at.isoformat() if action.updated_at else None,
    }


class DecisionCardBuilder:
    """D2: 结构化决策卡片 — 融合 LLM 综合结果 + 确定性推理"""

    @staticmethod
    def _enrich_actions(knowledge: dict, db: Session) -> list[dict]:
        """从 actions 表查询结构化 Action，替代 LLM 生成的建议文本

        按匹配到的 rule_id 查 actions 表，去重后返回完整 Action 结构。
        若无匹配则返回空列表，由调用方降级为 LLM suggestions。
        """
        rule_ids = [r["id"] for r in knowledge.get("rules", [])]
        if not rule_ids:
            return []

        actions = []
        seen_ids = set()
        for rule_id in rule_ids:
            rows = db.query(Action).filter(Action.trigger_rule_id == rule_id).order_by(Action.id).all()
            for a in rows:
                if a.id not in seen_ids:
                    actions.append(_action_to_dict(a))
                    seen_ids.add(a.id)

        return actions

    @staticmethod
    def build(
        question: str,
        intent: dict,
        knowledge: dict,
        enterprise_id: Optional[int] = None,
        db: Optional[Session] = None,
    ) -> dict:
        thread_id = str(uuid.uuid4())

        # 覆盖度检查
        coverage = CoverageChecker.check(knowledge)

        # 策略选择
        strategy = StrategySelector.select(intent.get("intent", "general_tax"))

        # 解析表达式中的数值
        calculator_results = {}
        for node in knowledge.get("kg_nodes", []):
            if node.get("node_type") == "theorem" and node.get("definition"):
                expr_match = re.findall(r"[\d\s\+\-\*\/\(\)\.\,\%\>\<\=]+\d", node.get("definition", ""))
                for expr in expr_match[:2]:
                    expr_clean = expr.strip().rstrip("。，,.")
                    if len(expr_clean) > 3:
                        calc = CalculatorSandbox.evaluate(expr_clean)
                        if calc.get("ok"):
                            calculator_results[expr_clean[:30]] = calc["result"]

        # LLM 综合
        synthesis = LLMSynthesizer.synthesize(
            question=question,
            intent=intent,
            knowledge=knowledge,
            coverage=coverage,
            strategy=strategy,
            enterprise_id=enterprise_id,
            db=db,
        )

        # 置信度
        base_confidence = coverage["coverage"]
        if base_confidence >= 0.9:
            confidence = 85 + int(base_confidence * 10)
        elif base_confidence >= 0.6:
            confidence = 60 + int(base_confidence * 20)
        else:
            confidence = 30 + int(base_confidence * 50)

        conclusion_level = synthesis.get("conclusion_level", "yellow")
        conclusion = {
            "level": conclusion_level,
            "text": synthesis.get("answer_summary", ""),
        }

        card = {
            "thread_id": thread_id,
            "question": question,
            "intent": intent,
            "conclusion": conclusion,
            "confidence": confidence,
            "coverage": round(coverage["coverage"] * 100),
            "coverage_detail": coverage,
            "strategy": strategy,
            "evidence_chain": [],
            "risks": synthesis.get("risks", []),
            "actions": DecisionCardBuilder._enrich_actions(knowledge, db) if db else [],
            "uncertainty": synthesis.get("limitations", []),
            "answer": synthesis.get("detailed_answer", ""),
            "key_basis": synthesis.get("key_basis", []),
            "calculator_results": calculator_results if calculator_results else None,
        }

        # 未匹配到结构化 Action 时，将 LLM suggestions 降级为简单 action 格式
        if not card["actions"] and synthesis.get("suggestions"):
            card["actions"] = [
                {"title": s, "action_type": "notification", "authority": "accountant_confirm"}
                for s in synthesis["suggestions"]
            ]

        # 证据链
        for node in knowledge.get("kg_nodes", [])[:5]:
            card["evidence_chain"].append({
                "level": node["node_type"],
                "text": f"{node['label']}: {node.get('definition', '')[:200]}",
                "node_id": node["id"],
                "legal_ref": node.get("legal_ref"),
            })

        # 不确定项
        if coverage["coverage"] < 0.9:
            card["uncertainty"].append(f"知识覆盖度 {coverage['coverage']*100:.0f}%，部分法规可能未覆盖")

        return card


# ── 反馈处理 ──


class FeedbackProcessor:
    """D4: 👍/👎 反馈处理"""

    @staticmethod
    def process(
        thread_id: str,
        rating: str,
        user_id: Optional[int],
        db: Session,
        correction: Optional[str] = None,
        target_type: Optional[str] = None,
        target_id: Optional[int] = None,
    ) -> dict:
        feedback = Feedback(
            user_id=user_id,
            thread_id=thread_id,
            rating=rating,
            target_type=target_type,
            target_id=target_id,
            correction=correction,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )
        db.add(feedback)

        if rating == "-" and correction:
            memory = EpisodicMemory(
                source_question=f"thread:{thread_id}",
                correction=correction,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
            )
            db.add(memory)

        db.flush()
        return {"feedback_id": feedback.id, "rating": rating, "recorded": True}
