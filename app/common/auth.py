"""JWT 认证依赖 — MVP 模式可配置跳过

整体方案 §7 安全要求：
  - 所有非公开 API 须验证 JWT
  - MVP 阶段：开发模式通过环境变量 JWT_AUTH_ENABLED=false 跳过认证
  - 生产模式：JWT_AUTH_ENABLED=true 强制验证
"""

import logging
import os

from fastapi import Depends, HTTPException, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import jwt, JWTError
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.models.enterprises import User

logger = logging.getLogger(__name__)

security = HTTPBearer(auto_error=False)

# MVP 模式：环境变量控制
_AUTH_ENABLED = os.getenv("JWT_AUTH_ENABLED", "false").lower() == "true"


class CurrentUser:
    """当前用户上下文"""
    def __init__(self, user_id: int, tenant_id: int, username: str, role: str):
        self.user_id = user_id
        self.tenant_id = tenant_id
        self.username = username
        self.role = role


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Security(security),
    db: Session = Depends(get_db),
) -> CurrentUser:
    """获取当前登录用户（JWT 验证）

    MVP 模式（JWT_AUTH_ENABLED=false）：
      - 有 token 则验证，无 token 返回 demo 用户
      - 所有 API 可用，多租户隔离不生效

    生产模式（JWT_AUTH_ENABLED=true）：
      - 无 token → 401
      - token 无效 → 401
      - 用户不存在 → 401
    """
    if not _AUTH_ENABLED:
        # MVP 模式：尝试解析 token，失败返回 demo 用户
        if credentials:
            try:
                payload = jwt.decode(
                    credentials.credentials,
                    settings.JWT_SECRET_KEY,
                    algorithms=["HS256"],
                )
                user_id = payload.get("sub")
                if user_id:
                    user = db.query(User).filter(User.id == int(user_id)).first()
                    if user:
                        return CurrentUser(
                            user_id=user.id,
                            tenant_id=user.tenant_id,
                            username=user.username,
                            role=user.role,
                        )
            except (JWTError, ValueError) as e:
                logger.debug("MVP mode: JWT decode failed: %s", e)

        # Fallback: demo 用户
        return CurrentUser(
            user_id=1,
            tenant_id=1,
            username="demo",
            role="admin",
        )

    # 生产模式：强制验证
    if not credentials:
        raise HTTPException(401, detail="未提供认证令牌")

    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.JWT_SECRET_KEY,
            algorithms=["HS256"],
        )
        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(401, detail="无效的认证令牌")
    except JWTError as e:
        raise HTTPException(401, detail=f"认证令牌验证失败: {str(e)}")

    user = db.query(User).filter(User.id == int(user_id)).first()
    if not user:
        raise HTTPException(401, detail="用户不存在")

    return CurrentUser(
        user_id=user.id,
        tenant_id=user.tenant_id,
        username=user.username,
        role=user.role,
    )
