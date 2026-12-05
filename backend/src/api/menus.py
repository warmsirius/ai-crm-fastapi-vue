"""菜单路由（T021）：仅当前用户可见菜单树（全量树属 US5 管理端）。"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.envelope import ok
from src.core.security import get_current_user
from src.db import get_session
from src.models import User
from src.services import menu_service

router = APIRouter(prefix="/menus")


@router.get("/my")
async def my_menus(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> dict:
    return ok(await menu_service.visible_menu_tree(session, user.id))
