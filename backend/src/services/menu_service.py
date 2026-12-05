"""菜单可见性服务（T021，FR-019）：启用 ∧（无权限点 ∨ 用户拥有权限点），两 level 树。"""

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import Menu, Permission, Status
from src.services.permission_service import get_permission_codes


def _node(menu: Menu, children: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    return {
        "id": menu.id,
        "parentId": menu.parent_id,
        "name": menu.name,
        "sort": menu.sort,
        "permissionId": menu.permission_id,
        "children": children or [],
    }


async def visible_menu_tree(session: AsyncSession, user_id: str) -> list[dict[str, Any]]:
    """当前用户可见菜单树（最多两级，同级按 sort；父级不可见则整个子树隐藏）。"""
    codes = await get_permission_codes(session, user_id)
    menus = (
        (
            await session.execute(
                select(Menu).where(Menu.status == Status.enabled).order_by(Menu.sort)
            )
        )
        .scalars()
        .all()
    )

    # 菜单绑定的权限点 code（仅有绑定菜单时才需要查询）
    perm_code_by_id: dict[int, str] = {}
    if any(m.permission_id is not None for m in menus):
        perm_code_by_id = dict(
            (await session.execute(select(Permission.id, Permission.code))).all()
        )

    def visible(menu: Menu) -> bool:
        return menu.permission_id is None or perm_code_by_id.get(menu.permission_id) in codes

    # 查询结果已按 sort 排序，过滤后父/子相对顺序天然保持
    parents: list[Menu] = []
    children_by_parent: dict[int, list[Menu]] = {}
    for menu in (m for m in menus if visible(m)):
        if menu.parent_id is None:
            parents.append(menu)
        else:
            children_by_parent.setdefault(menu.parent_id, []).append(menu)

    return [
        _node(parent, [_node(child) for child in children_by_parent.get(parent.id, [])])
        for parent in parents
    ]
