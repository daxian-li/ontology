"""采集服务 — 文档解析 + 双模型提取 + 结构化导入

C1: DocumentParser → raw_materials
C2/C2a: DualModelExtractor → candidates
C3: StructuredImporter → structured_data
"""

import hashlib
import json
import logging
import uuid
from datetime import datetime
from io import BytesIO
from pathlib import Path
from typing import Optional

from sqlalchemy.orm import Session

from app.common.llm_client import call_llm, call_dual_model
from app.models.raw_materials import RawMaterial, StructuredImport
from app.models.candidates import Candidate

logger = logging.getLogger(__name__)

# ── 提取 JSON Schema ──

EXTRACTION_SCHEMA = {
    "type": "object",
    "properties": {
        "entities": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "实体名称"},
                    "entity_type": {
                        "type": "string",
                        "enum": [
                            "Regulation", "TaxType", "Enterprise", "Scenario",
                            "Rule", "Parameter", "Action", "Risk"
                        ],
                        "description": "实体类型"
                    },
                    "definition": {"type": "string", "description": "实体定义/描述"},
                    "source_span": {"type": "string", "description": "原文中的精确引用段落（≤ 200 字）"},
                    "domain": {"type": "string", "description": "建议域标签"},
                    "cluster": {"type": "string", "description": "建议簇标签"},
                    "block": {"type": "string", "description": "建议块标签"},
                    "confidence": {"type": "number", "description": "置信度 0-1"},
                },
                "required": ["name", "entity_type", "source_span"],
            },
        },
        "relations": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "source_name": {"type": "string", "description": "源实体名称"},
                    "target_name": {"type": "string", "description": "目标实体名称"},
                    "edge_type": {
                        "type": "string",
                        "enum": [
                            "derives_from", "sourced_from", "constrains", "depends_on",
                            "applies_to", "relates_to", "contradicts", "supersedes",
                            "triggers", "affects", "requires", "has_evidence",
                        ],
                    },
                    "description": {"type": "string"},
                    "confidence": {"type": "number"},
                },
                "required": ["source_name", "target_name", "edge_type"],
            },
        },
    },
    "required": ["entities", "relations"],
}


# ═══════════════════════════════════════════════
# DocumentParser — C1
# ═══════════════════════════════════════════════

MAX_FILE_SIZE = 20 * 1024 * 1024  # 20MB
CHUNK_SIZE = 2000  # 每块字符数


class DocumentParser:
    """文档解析器 — 支持 PDF/Word/MD/HTML/Excel → raw_materials"""

    SUPPORTED_FORMATS = {"pdf", "docx", "md", "txt", "html", "xlsx"}

    @staticmethod
    def parse(filename: str, content: bytes, db: Session) -> list[RawMaterial]:
        """解析文件内容为 raw_material chunks"""
        fmt = Path(filename).suffix.lower().lstrip(".")
        if fmt not in DocumentParser.SUPPORTED_FORMATS:
            raise ValueError(f"不支持的文件格式: {fmt}")

        if len(content) > MAX_FILE_SIZE:
            raise ValueError(f"文件超过最大限制 {MAX_FILE_SIZE // 1024 // 1024}MB")

        text = DocumentParser._extract_text(filename, content, fmt)
        if not text or not text.strip():
            raise ValueError("文件内容为空或无法解析")

        chunks = DocumentParser._chunk_text(text)
        batch_id = str(uuid.uuid4())
        now = datetime.utcnow()

        records = []
        for i, chunk_text in enumerate(chunks):
            record = RawMaterial(
                source_filename=filename,
                source_format=fmt,
                chunk_index=i,
                text=chunk_text,
                metadata_json=json.dumps({"chunk_count": len(chunks)}, ensure_ascii=False),
                status="active",
                ingested_at=now,
                source_batch_id=batch_id,
                created_at=now,
                updated_at=now,
            )
            db.add(record)
            records.append(record)

        db.flush()
        logger.info("DocumentParser: %s → %d chunks (batch=%s)", filename, len(records), batch_id)
        return records

    @staticmethod
    def _extract_text(filename: str, content: bytes, fmt: str) -> str:
        """根据格式提取文本"""
        if fmt == "pdf":
            return DocumentParser._parse_pdf(content)
        elif fmt == "docx":
            return DocumentParser._parse_docx(content)
        elif fmt == "xlsx":
            return DocumentParser._parse_xlsx(content)
        elif fmt in ("md", "txt", "html"):
            return content.decode("utf-8", errors="replace")
        else:
            raise ValueError(f"不支持的格式: {fmt}")

    @staticmethod
    def _parse_pdf(content: bytes) -> str:
        try:
            import pdfplumber
            with pdfplumber.open(BytesIO(content)) as pdf:
                pages = []
                for page in pdf.pages:
                    t = page.extract_text()
                    if t:
                        pages.append(t)
                return "\n\n".join(pages)
        except ImportError:
            raise RuntimeError("pdfplumber 未安装")
        except Exception as e:
            logger.warning("PDF 解析降级: %s", e)
            # fallback: try PyPDF2
            try:
                from PyPDF2 import PdfReader
                reader = PdfReader(BytesIO(content))
                return "\n\n".join(p.extract_text() or "" for p in reader.pages)
            except Exception:
                raise ValueError(f"PDF 解析失败: {e}")

    @staticmethod
    def _parse_docx(content: bytes) -> str:
        try:
            from docx import Document
            doc = Document(BytesIO(content))
            return "\n".join(p.text for p in doc.paragraphs if p.text.strip())
        except ImportError:
            raise RuntimeError("python-docx 未安装")
        except Exception as e:
            raise ValueError(f"Word 解析失败: {e}")

    @staticmethod
    def _parse_xlsx(content: bytes) -> str:
        try:
            from openpyxl import load_workbook
            wb = load_workbook(BytesIO(content), read_only=True, data_only=True)
            rows = []
            for sheet_name in wb.sheetnames:
                ws = wb[sheet_name]
                rows.append(f"## Sheet: {sheet_name}")
                for row in ws.iter_rows(values_only=True):
                    cells = [str(c) if c is not None else "" for c in row]
                    if any(cells):
                        rows.append("\t".join(cells))
            return "\n".join(rows)
        except ImportError:
            raise RuntimeError("openpyxl 未安装")
        except Exception as e:
            raise ValueError(f"Excel 解析失败: {e}")

    @staticmethod
    def _chunk_text(text: str) -> list[str]:
        """将文本按段落分块，每块不超过 CHUNK_SIZE 字符"""
        paragraphs = text.split("\n")
        chunks = []
        current = ""

        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            if len(current) + len(para) + 1 > CHUNK_SIZE:
                if current:
                    chunks.append(current)
                current = para
            else:
                current = current + "\n" + para if current else para

        if current:
            chunks.append(current)
        return chunks or [text]  # 至少返回一个块


# ═══════════════════════════════════════════════
# DualModelExtractor — C2/C2a
# ═══════════════════════════════════════════════

EXTRACTION_SYSTEM_PROMPT = """你是一个财税领域知识提取专家。从给定的文本段落中提取：

1. **实体 (entities)**：财税法规、税种、规则、参数、场景、风险、操作等
   - 实体类型必须是：Regulation（法规）/ TaxType（税种）/ Enterprise（企业）/ Scenario（场景）/ Rule（规则）/ Parameter（参数）/ Action（操作）/ Risk（风险）
   - name: 实体名称（≤ 50 字）
   - definition: 一句话精确定义
   - source_span: 原文中的精确引用段落（≤ 200 字），必须能在原文中找到
   - domain: 建议域标签（如 B1=增值税, B2=企业所得税）
   - element_type: 法规条款主题分类，必须是以下 18 类之一：
     纳税义务人、课税对象、计税依据、税率、纳税环节、纳税期限、
     税务登记、账簿凭证发票管理、纳税申报、税款征收、税务检查、
     税收保全与强制执行、税务争议处理、纳税地点、税收优惠、
     加成加倍征收、违章处理、征税主体
   - extension_type: 定理延伸类型（仅 Rule 类型使用），必须是以下 11 种之一：
     身份认定、程序义务、税率适用、免税/减税、不得扣除、视同/推定、
     计算公式、范围细化、条件判断、时效规则、救济程序

2. **关系 (relations)**：实体之间的语义关系
   - edge_type 是下列之一：derives_from（定理从公理推导）, sourced_from（来源于法规）, constrains（约束）, depends_on（前提依赖）, applies_to（适用范围）, relates_to（一般关联）, contradicts（矛盾）, supersedes（替代）
   - source_name 和 target_name 必须与 entities 中的 name 完全一致

只提取文本中明确出现的实体和关系，不要编造。"""


class DualModelExtractor:
    """双模型提取器 — Kimi + DeepSeek 同时提取，仲裁分歧"""

    @staticmethod
    def extract(chunk_id: int, text: str, db: Session, few_shot_ids: Optional[list[int]] = None) -> list[Candidate]:
        """从文本块中提取实体和关系"""
        batch_id = str(uuid.uuid4())

        # 加载 few-shot 示例
        few_shots = DualModelExtractor._load_few_shots(db, few_shot_ids)

        # 截断文本（避免超 token 限制）
        truncated = text[:6000] if len(text) > 6000 else text

        # 双模型并行提取
        results = call_dual_model(
            system_prompt=EXTRACTION_SYSTEM_PROMPT,
            user_prompt=f"请从以下文本中提取实体和关系：\n\n{truncated}",
            response_format=EXTRACTION_SCHEMA,
            few_shots=few_shots,
        )

        # 仲裁：比较两个模型的结果
        candidates = DualModelExtractor._arbitrate(
            results, chunk_id, batch_id, db
        )
        return candidates

    @staticmethod
    def _load_few_shots(db: Session, specific_ids: Optional[list[int]] = None) -> list[dict]:
        """加载 few-shot 示例"""
        from app.models.extraction_metrics import FewShotExample

        query = db.query(FewShotExample)
        if specific_ids:
            query = query.filter(FewShotExample.id.in_(specific_ids))
        else:
            query = query.filter(
                FewShotExample.quality_score >= 4.5
            ).order_by(FewShotExample.usage_count.desc(), FewShotExample.last_used_at.desc())

        examples = query.limit(3).all()
        shots = []
        for ex in examples:
            shots.append({
                "input": ex.source_span,
                "output": json.loads(ex.expected_output) if isinstance(ex.expected_output, str) else ex.expected_output,
            })
        return shots

    @staticmethod
    def _arbitrate(
        results: dict,
        chunk_id: int,
        batch_id: str,
        db: Session,
    ) -> list[Candidate]:
        """双模型仲裁：合并两个模型的提取结果并标记分歧"""
        kimi_result = results.get("kimi", {})
        ds_result = results.get("deepseek", {})

        kimi_entities = kimi_result.get("entities", []) if isinstance(kimi_result, dict) else []
        ds_entities = ds_result.get("entities", []) if isinstance(ds_result, dict) else []

        now = datetime.utcnow()
        candidates = []

        # 构建 Kimi 实体索引：name → entity
        kimi_map = {e["name"]: e for e in kimi_entities if isinstance(e, dict)}
        ds_map = {e["name"]: e for e in ds_entities if isinstance(e, dict)}

        all_names = set(kimi_map.keys()) | set(ds_map.keys())

        for name in all_names:
            kimi_e = kimi_map.get(name)
            ds_e = ds_map.get(name)

            if kimi_e and ds_e:
                # 两个模型都提取了 → 比较一致性
                same_type = kimi_e.get("entity_type") == ds_e.get("entity_type")

                if same_type:
                    # MATCH: 同名同类型 → 高置信度
                    defs_similar = DualModelExtractor._jaccard_similarity(
                        kimi_e.get("definition", ""),
                        ds_e.get("definition", ""),
                    )
                    status = "candidate" if defs_similar > 0.7 else "pending_review"
                    confidence = 0.85 if defs_similar > 0.7 else 0.6
                    dual_status = "match"
                else:
                    # CONFLICT: 同名不同类型 → 低置信度
                    status = "pending_arbitration"
                    confidence = 0.3
                    dual_status = "conflict"

                entity_type = kimi_e.get("entity_type", "")
                definition = kimi_e.get("definition", "")
                source_span = kimi_e.get("source_span", "")

            elif kimi_e:
                # 仅 Kimi 提取
                status = "pending_review"
                confidence = 0.55
                dual_status = "partial"
                entity_type = kimi_e.get("entity_type", "")
                definition = kimi_e.get("definition", "")
                source_span = kimi_e.get("source_span", "")

            elif ds_e:
                # 仅 DeepSeek 提取
                status = "pending_review"
                confidence = 0.5
                dual_status = "partial"
                entity_type = ds_e.get("entity_type", "")
                definition = ds_e.get("definition", "")
                source_span = ds_e.get("source_span", "")

            else:
                continue

            # 跳过无效实体
            if not name or not entity_type:
                continue

            candidate = Candidate(
                name=name,
                entity_type=entity_type,
                definition=definition,
                suggested_domain=kimi_e.get("domain", "") if kimi_e else ds_e.get("domain", ""),
                suggested_cluster=kimi_e.get("cluster", "") if kimi_e else ds_e.get("cluster", ""),
                suggested_block=kimi_e.get("block", "") if kimi_e else ds_e.get("block", ""),
                status=status,
                confidence=confidence,
                extraction_batch_id=batch_id,
                model_provider="kimi+deepseek",
                dual_status=dual_status,
                source="llm_extract",
                source_chunk_id=chunk_id,
                source_span=source_span,
                created_at=now,
                updated_at=now,
            )
            db.add(candidate)
            candidates.append(candidate)

        db.flush()
        logger.info(
            "DualModelExtractor: chunk=%d → %d candidates (match=%d conflict=%d partial=%d)",
            chunk_id,
            len(candidates),
            sum(1 for c in candidates if c.dual_status == "match"),
            sum(1 for c in candidates if c.dual_status == "conflict"),
            sum(1 for c in candidates if c.dual_status == "partial"),
        )
        return candidates

    @staticmethod
    def _jaccard_similarity(a: str, b: str) -> float:
        """计算两个字符串的 Jaccard 相似度"""
        if not a or not b:
            return 0.0
        set_a = set(a)
        set_b = set(b)
        intersection = len(set_a & set_b)
        union = len(set_a | set_b)
        return intersection / union if union > 0 else 0.0


# ═══════════════════════════════════════════════
# StructuredImporter — C3
# ═══════════════════════════════════════════════

REQUIRED_FIELDS = {"name", "entity_type"}


class StructuredImporter:
    """结构化导入器 — CSV/Excel → structured_data"""

    @staticmethod
    def import_file(
        filename: str,
        content: bytes,
        field_mapping: dict[str, str],  # {"列名": "name/entity_type/description/..."}
        db: Session,
    ) -> list[StructuredImport]:
        """导入 CSV 或 Excel 文件"""
        fmt = Path(filename).suffix.lower().lstrip(".")
        if fmt not in ("csv", "xlsx"):
            raise ValueError(f"不支持的文件格式: {fmt}，仅支持 csv/xlsx")

        if fmt == "csv":
            rows_data = StructuredImporter._parse_csv(content)
        else:
            rows_data = StructuredImporter._parse_xlsx_rows(content)

        batch_id = str(uuid.uuid4())
        now = datetime.utcnow()
        records = []

        for i, row in enumerate(rows_data):
            mapped = StructuredImporter._apply_mapping(row, field_mapping, i)

            # 必填校验
            if not mapped.get("name") or not mapped.get("entity_type"):
                record = StructuredImport(
                    source_filename=filename,
                    source_format=fmt,
                    row_index=i,
                    mapped_fields=json.dumps(mapped, ensure_ascii=False),
                    name=mapped.get("name", ""),
                    entity_type=mapped.get("entity_type", ""),
                    description=mapped.get("description", ""),
                    status="rejected",
                    error_reason=f"缺少必填字段: {REQUIRED_FIELDS - set(mapped.keys())}",
                    source_batch_id=batch_id,
                    created_at=now,
                    updated_at=now,
                )
            else:
                record = StructuredImport(
                    source_filename=filename,
                    source_format=fmt,
                    row_index=i,
                    mapped_fields=json.dumps(mapped, ensure_ascii=False),
                    name=mapped["name"],
                    entity_type=mapped["entity_type"],
                    description=mapped.get("description", ""),
                    status="imported",
                    source_batch_id=batch_id,
                    created_at=now,
                    updated_at=now,
                )

            db.add(record)
            records.append(record)

        db.flush()
        imported_count = sum(1 for r in records if r.status == "imported")
        logger.info("StructuredImporter: %s → %d 行（%d 导入, %d 拒绝）", filename, len(records), imported_count, len(records) - imported_count)
        return records

    @staticmethod
    def _parse_csv(content: bytes) -> list[dict]:
        import csv
        text = content.decode("utf-8", errors="replace")
        reader = csv.DictReader(text.splitlines())
        return list(reader)

    @staticmethod
    def _parse_xlsx_rows(content: bytes) -> list[dict]:
        from openpyxl import load_workbook
        wb = load_workbook(BytesIO(content), read_only=True, data_only=True)
        ws = wb.active

        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            return []

        headers = [str(h).strip() if h else f"col_{i}" for i, h in enumerate(rows[0])]

        result = []
        for row in rows[1:]:
            d = {}
            for i, cell in enumerate(row):
                if i < len(headers):
                    d[headers[i]] = str(cell).strip() if cell is not None else ""
            if any(d.values()):
                result.append(d)
        return result

    @staticmethod
    def _apply_mapping(row: dict, field_mapping: dict, row_index: int) -> dict:
        """根据 field_mapping 将原始列映射到标准字段"""
        # field_mapping: {"原始列名": "目标字段名"}
        mapped = {}
        for col_name, target_field in field_mapping.items():
            if col_name in row:
                mapped[target_field] = row[col_name]
            else:
                logger.warning("行 %d: 列 '%s' 不存在，跳过映射", row_index, col_name)
        return mapped
