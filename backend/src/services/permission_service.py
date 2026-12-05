"""权限点查询：require_permission（core/deps）、/auth/me、菜单可见性共用（DRY）。"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import Permission, Role, Status, role_permission, user_role


async def get_permission_codes(session: AsyncSession, user_id: str) -> set[str]:
    """用户全部启用角色的启用权限点编码并集（FR-014）。"""
    stmt = (
        select(Permission.code)
        .join(role_permission, role_permission.c.permission_id == Permission.id)
        .join(Role, Role.id == role_permission.c.role_id)
        .join(user_role, user_role.c.role_id == Role.id)
        .where(
            user_role.c.user_id == user_id,
            Permission.status == Status.enabled,
            Role.status == Status.enabled,
        )
    )
    return set((await session.execute(stmt)).scalars())
