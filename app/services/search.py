"""统一检索服务 — FTS5 + ChromaDB 并行检索"""

import logging
import time
from typing import Optional

from sqlalchemy.orm import Session
from sqlalchemy import text

from app.models.kg_nodes import KgNode
from app.models.knowledge_blocks import KnowledgeBlock
from app.models.raw_materials import RawMaterial

logger = logging.getLogger(__name__)


class SearchService:
    """统一检索 — 多源并行召回"""

    @staticmethod
    def search(
        query: str,
        db: Session,
        top_k: int = 10,
        chroma_client=None,
    ) -> dict:
        """多源检索 + 合并排序"""
        t0 = time.time()

        results = {
            "query": query,
            "results": [],
            "sources": {},
            "took_ms": 0,
        }

        # 1. FTS5 关键词检索
        fts_results = SearchService._fts5_search(query, db, top_k)
        results["sources"]["fts5"] = {"count": len(fts_results), "took_ms": 0}

        # 2. SQL LIKE 后备检索（kg_nodes + knowledge_blocks）
        like_start = time.time()
        node_results = db.query(KgNode).filter(
            KgNode.label.contains(query)
        ).limit(top_k).all()

        block_results = db.query(KnowledgeBlock).filter(
            KnowledgeBlock.content.contains(query)
        ).limit(top_k).all()

        raw_results = db.query(RawMaterial).filter(
            RawMaterial.text.contains(query)
        ).limit(top_k).all()

        like_took = (time.time() - like_start) * 1000
        results["sources"]["like"] = {
            "count": len(node_results) + len(block_results) + len(raw_results),
            "took_ms": round(like_took, 1),
        }

        # 3. 合并去重排序
        seen = set()
        merged = []

        for r in fts_results:
            key = r["type"] + ":" + str(r["id"])
            if key not in seen:
                seen.add(key)
                merged.append(r)

        for node in node_results:
            key = f"kg_node:{node.id}"
            if key not in seen:
                seen.add(key)
                merged.append({
                    "id": node.id,
                    "type": "kg_node",
                    "node_type": node.node_type,
                    "title": node.label,
                    "snippet": (node.definition or "")[:200],
                    "domain": node.domain_id,
                })

        for block in block_results:
            key = f"knowledge_block:{block.id}"
            if key not in seen:
                seen.add(key)
                merged.append({
                    "id": block.id,
                    "type": "knowledge_block",
                    "block_type": block.block_type,
                    "title": block.title,
                    "snippet": (block.content or "")[:200],
                    "domain": block.domain_id,
                })

        for raw in raw_results:
            key = f"raw_material:{raw.id}"
            if key not in seen:
                seen.add(key)
                merged.append({
                    "id": raw.id,
                    "type": "raw_material",
                    "title": f"{raw.source_filename} (chunk {raw.chunk_index})",
                    "snippet": (raw.text or "")[:200],
                })

        results["results"] = merged[:top_k]
        results["took_ms"] = round((time.time() - t0) * 1000, 1)

        logger.info("Search: '%s' → %d results in %.1fms", query, len(merged), results["took_ms"])
        return results

    @staticmethod
    def _fts5_search(query: str, db: Session, top_k: int) -> list[dict]:
        """FTS5 全文检索"""
        results = []
        try:
            # 尝试 FTS5 查询（如果 FTS5 虚拟表已创建）
            clean = query.replace("'", "''")
            sql = text("""
                SELECT 'knowledge_block' as source_type, id, title, snippet(knowledge_blocks_fts, 0, '<mark>', '</mark>', '...', 40) as snippet
                FROM knowledge_blocks_fts
                WHERE content MATCH :q
                LIMIT :k
            """)
            rows = db.execute(sql, {"q": clean, "k": top_k}).fetchall()
            for row in rows:
                results.append({
                    "id": row.id,
                    "type": "knowledge_block",
                    "title": row.title,
                    "snippet": row.snippet,
                })
        except Exception:
            # FTS5 表可能不存在，静默降级
            pass
        return results
