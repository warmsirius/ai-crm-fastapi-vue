"""初始化数据（T016）：幂等写入完整权限角色 + 系统管理菜单树。

内置超管不在此建号（FR-025 语义）：超管账号由 frontend/server 侧 better-auth 引导
创建（admin@crm.local）；业务库在用户首次登录时经 JWT claims 自动落库
（core/security.py provision_user），admin@crm.local / 业务库首个用户绑定 super_admin。
用法：`uv run python -m src.core.seed`（可重复执行，已存在即跳过）。
"""

import asyncio

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.db import engine, session_factory
from src.models import Menu, Permission, PermissionType, Role, Status, role_permission

SUPER_ADMIN_EMAIL = "admin@crm.local"
SUPER_ADMIN_ROLE_CODE = "super_admin"
SYSTEM_MENU_NAME = "系统管理"

# 五个二级菜单（name, 权限点 code），顺序即显示顺序
SYSTEM_SUB_MENUS = [
    ("用户管理", "system:user"),
    ("菜单管理", "system:menu"),
    ("权限管理", "system:permission"),
    ("角色管理", "system:role"),
    ("字典管理", "system:dict"),
]


async def _first(session: AsyncSession, stmt):
    return (await session.execute(stmt)).scalars().first()


async def seed(session: AsyncSession) -> None:
    # 1) 完整权限角色（超管用户行由 better-auth 侧引导，首次登录自动落库，见模块注释）
    role = await _first(session, select(Role).where(Role.code == SUPER_ADMIN_ROLE_CODE))
    if role is None:
        role = Role(name="超级管理员", code=SUPER_ADMIN_ROLE_CODE, status=Status.enabled)
        session.add(role)
    await session.flush()

    # 2) 五个二级菜单权限点（type=menu）
    for name, code in SYSTEM_SUB_MENUS:
        if await _first(session, select(Permission).where(Permission.code == code)) is None:
            session.add(
                Permission(name=name, code=code, type=PermissionType.menu, status=Status.enabled)
            )
    await session.flush()

    # 3) 「系统管理」一级菜单 + 五个二级菜单
    parent = await _first(
        session,
        select(Menu).where(Menu.parent_id.is_(None), Menu.name == SYSTEM_MENU_NAME),
    )
    if parent is None:
        parent = Menu(name=SYSTEM_MENU_NAME, sort=1, status=Status.enabled)
        session.add(parent)
        await session.flush()
    for sort, (name, code) in enumerate(SYSTEM_SUB_MENUS, start=1):
        perm = await _first(session, select(Permission).where(Permission.code == code))
        child = await _first(
            session,
            select(Menu).where(Menu.parent_id == parent.id, Menu.name == name),
        )
        if child is None:
            session.add(
                Menu(
                    parent_id=parent.id,
                    name=name,
                    sort=sort,
                    status=Status.enabled,
                    permission_id=perm.id,
                )
            )

    # 4) 超管角色绑定当前全部权限点（重跑自动补齐新增权限）
    all_permissions = (await session.execute(select(Permission))).scalars().all()
    existing = set(
        (
            await session.execute(
                select(role_permission.c.permission_id).where(role_permission.c.role_id == role.id)
            )
        ).scalars()
    )
    for perm in all_permissions:
        if perm.id not in existing:
            await session.execute(
                role_permission.insert().values(role_id=role.id, permission_id=perm.id)
            )


async def main() -> None:
    async with session_factory() as session:
        async with session.begin():
            await seed(session)
    await engine.dispose()
    print("内置数据初始化完成")


if __name__ == "__main__":
    asyncio.run(main())
