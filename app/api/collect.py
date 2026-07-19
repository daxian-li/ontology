"""采集 API — 文档上传 + LLM 提取 + 结构化导入"""

import base64
import json
import logging
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, field_validator
from sqlalchemy.orm import Session

from app.db import get_db
from app.services.collection import DocumentParser, DualModelExtractor, StructuredImporter, MAX_FILE_SIZE
from app.models.raw_materials import RawMaterial
from app.models.candidates import Candidate

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/collect", tags=["collect"])

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".md", ".txt", ".html", ".xlsx", ".csv"}


class FileUploadBody(BaseModel):
    """文件上传请求体 — base64 编码，避免 python-multipart 依赖"""
    filename: str
    content_base64: str

    @field_validator("content_base64")
    @classmethod
    def validate_base64(cls, v: str) -> str:
        try:
            data = base64.b64decode(v, validate=True)
        except Exception:
            raise ValueError("content_base64 不是合法的 Base64 编码")
        if len(data) > MAX_FILE_SIZE:
            raise ValueError(f"文件大小超过限制 ({MAX_FILE_SIZE // (1024*1024)}MB)")
        return v

    @property
    def content_bytes(self) -> bytes:
        return base64.b64decode(self.content_base64)


class FileImportBody(BaseModel):
    """结构化导入请求体"""
    filename: str
    content_base64: str
    field_mapping: dict

    @field_validator("content_base64")
    @classmethod
    def validate_base64(cls, v: str) -> str:
        try:
            data = base64.b64decode(v, validate=True)
        except Exception:
            raise ValueError("content_base64 不是合法的 Base64 编码")
        if len(data) > MAX_FILE_SIZE:
            raise ValueError(f"文件大小超过限制 ({MAX_FILE_SIZE // (1024*1024)}MB)")
        return v

    @property
    def content_bytes(self) -> bytes:
        return base64.b64decode(self.content_base64)


@router.post("/documents/upload")
async def upload_document(
    body: FileUploadBody,
    db: Session = Depends(get_db),
):
    """上传并解析文档 → raw_materials 表

    支持格式: PDF, Word (.docx), Markdown (.md), TXT, HTML, Excel (.xlsx)
    单文件 ≤ 20MB，请求体使用 base64 编码文件内容。
    """
    if not body.filename:
        raise HTTPException(400, "缺少文件名")

    content = body.content_bytes
    if not content:
        raise HTTPException(400, "文件内容为空")

    try:
        chunks = DocumentParser.parse(body.filename, content, db)
        db.commit()
        return {
            "filename": body.filename,
            "format": Path(body.filename).suffix.lstrip("."),
            "chunks": len(chunks),
            "batch_id": chunks[0].source_batch_id if chunks else None,
            "chunk_ids": [c.id for c in chunks],
        }
    except ValueError as e:
        raise HTTPException(400, str(e))
    except RuntimeError as e:
        raise HTTPException(500, str(e))


@router.post("/documents/{chunk_id}/extract")
async def extract_from_chunk(
    chunk_id: int,
    db: Session = Depends(get_db),
):
    """对单个文本块执行双模型 LLM 提取 → candidates 表

    Kimi + DeepSeek 同时提取，自动仲裁分歧。
    """
    chunk = db.query(RawMaterial).filter(RawMaterial.id == chunk_id).first()
    if not chunk:
        raise HTTPException(404, f"文本块 {chunk_id} 不存在")
    if not chunk.text:
        raise HTTPException(400, "文本块内容为空")

    try:
        candidates = DualModelExtractor.extract(chunk_id, chunk.text, db)
        db.commit()

        return {
            "chunk_id": chunk_id,
            "candidate_count": len(candidates),
            "candidates": [
                {
                    "id": c.id,
                    "name": c.name,
                    "entity_type": c.entity_type,
                    "confidence": c.confidence,
                    "dual_status": c.dual_status,
                    "status": c.status,
                }
                for c in candidates
            ],
            "summary": {
                "match": sum(1 for c in candidates if c.dual_status == "match"),
                "conflict": sum(1 for c in candidates if c.dual_status == "conflict"),
                "partial": sum(1 for c in candidates if c.dual_status == "partial"),
            },
        }
    except Exception as e:
        logger.error("LLM 提取失败: chunk=%d error=%s", chunk_id, str(e))
        raise HTTPException(502, f"LLM 提取失败: {str(e)}")


@router.post("/documents/import")
async def import_structured(
    body: FileImportBody,
    db: Session = Depends(get_db),
):
    """导入结构化文件（CSV/Excel）→ structured_data 表

    field_mapping: 字段名映射，如 {"客户名称": "name", "纳税人类型": "entity_type"}
    """
    if not body.filename:
        raise HTTPException(400, "缺少文件名")

    content = body.content_bytes
    if not content:
        raise HTTPException(400, "文件内容为空")

    try:
        records = StructuredImporter.import_file(body.filename, content, body.field_mapping, db)
        db.commit()

        return {
            "filename": body.filename,
            "total_rows": len(records),
            "imported": sum(1 for r in records if r.status == "imported"),
            "rejected": sum(1 for r in records if r.status == "rejected"),
            "rejected_rows": [
                {"row": r.row_index, "reason": r.error_reason}
                for r in records if r.status == "rejected"
            ],
        }
    except ValueError as e:
        raise HTTPException(400, str(e))
