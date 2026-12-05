"""认证路由（T020，contracts §1）。"""

from typing import AsyncIterator

import httpx
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.envelope import ok
from src.core.security import get_current_user
from src.db import get_session
from src.models import User
from src.schemas.auth import LoginRequest
from src.services import auth_service, menu_service
from src.services.permission_service import get_permission_codes

router = APIRouter(prefix="/auth")


async def better_auth_client() -> AsyncIterator[httpx.AsyncClient]:
    """better-auth HTTP 客户端（cookie 跨请求保留）；测试经 dependency_overrides 注入 mock。"""
    async with httpx.AsyncClient(timeout=10) as client:
        yield client


@router.get("/methods")
async def login_methods() -> dict:
    """登录页可用方式（公开）：由部署环境变量静态决定。"""
    return ok(auth_service.login_methods())


@router.post("/login/password")
async def login_password(
    body: LoginRequest,
    session: AsyncSession = Depends(get_session),
    http_client: httpx.AsyncClient = Depends(better_auth_client),
) -> dict:
    token, user = await auth_service.login_with_password(
        session, body.email, body.password, http_client
    )
    return ok({"accessToken": token, "user": user})


@router.get("/me")
async def me(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> dict:
    permission_codes = sorted(await get_permission_codes(session, user.id))
    menus = await menu_service.visible_menu_tree(session, user.id)
    return ok(
        {
            "user": auth_service.user_payload(user),
            "permissionCodes": permission_codes,
            "menus": menus,
        }
    )


@router.post("/logout")
async def logout(_: User = Depends(get_current_user)) -> dict:
    # JWT 无状态：登出即客户端丢弃凭证；服务端吊销（Redis 黑名单）本期 YAGNI 不实现
    return ok()
