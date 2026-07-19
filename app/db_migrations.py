"""数据库迁移 — 启动时自动添加缺失列，幂等安全"""

import logging
from sqlalchemy import text
from sqlalchemy.engine import Engine

logger = logging.getLogger(__name__)

MIGRATIONS = [
    {
        "id": "m001_add_credibility_to_knowledge_blocks",
        "description": "knowledge_blocks 表添加 credibility 列（四行三列铁律要求）",
        "check_sql": "SELECT credibility FROM knowledge_blocks LIMIT 0",
        "apply_sql": "ALTER TABLE knowledge_blocks ADD COLUMN credibility VARCHAR(20) NOT NULL DEFAULT 'corollary'",
    },
]


def run_migrations(engine: Engine):
    """执行所有待迁移（幂等：已存在的列跳过）"""
    with engine.connect() as conn:
        for m in MIGRATIONS:
            try:
                conn.execute(text(m["check_sql"]))
                conn.commit()
                logger.debug("迁移 %s 已存在，跳过", m["id"])
            except Exception:
                logger.info("执行迁移: %s — %s", m["id"], m["description"])
                try:
                    conn.execute(text(m["apply_sql"]))
                    conn.commit()
                    logger.info("迁移 %s 完成", m["id"])
                except Exception as e:
                    logger.warning("迁移 %s 失败（非致命）: %s", m["id"], e)
                    conn.rollback()
