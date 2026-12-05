"""权限校验依赖（T015）：require_permission(code)，无权限 → 40301。"""

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import PermissionDeniedError
from src.core.security import get_current_user
from src.db import get_session
from src.models import User
from src.services.permission_service import get_permission_codes


def require_permission(code: str):
    """返回依赖：当前用户权限点并集中须含 code（查询逻辑复用 permission_service）。"""

    async def checker(
        user: User = Depends(get_current_user),
        session: AsyncSession = Depends(get_session),
    ) -> User:
        if code not in await get_permission_codes(session, user.id):
            raise PermissionDeniedError()
        return user

    return checker
