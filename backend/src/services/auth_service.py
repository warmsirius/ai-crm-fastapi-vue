"""认证业务逻辑（T020，US1）：better-auth 密码登录、登录方式感知、用户视图。"""

from typing import Any

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from src.core import security
from src.core.config import settings
from src.core.exceptions import AppError
from src.models import User


class BadCredentialsError(AppError):
    """40001 凭证错误（FR-001：不区分账号/密码错误）。"""

    def __init__(self) -> None:
        super().__init__("邮箱或密码错误", code=40001, http_status=400)


def login_methods() -> dict[str, bool]:
    """登录方式由部署环境静态配置决定（未配 OAuth clientId 即不可用）。"""
    return {
        "password": True,
        "google": bool(settings.google_client_id),
        "wechat": bool(settings.wechat_client_id),
    }


def user_payload(user: User) -> dict[str, Any]:
    """用户视图（camelCase，宪法 V）。"""
    return {
        "id": user.id,
        "username": user.username,
        "name": user.name,
        "status": user.status.value,
    }


def _extract_jwt(response: httpx.Response) -> str:
    """兼容 token 端点响应：JSON {"token": …}（better-auth 默认）或纯文本 JWT。"""
    text = response.text.strip()
    if text.startswith("{"):
        data = response.json()
        for key in ("token", "jwt", "accessToken"):
            if data.get(key):
                return str(data[key])
    return text


async def login_with_password(
    session: AsyncSession,
    email: str,
    password: str,
    http_client: httpx.AsyncClient,
) -> tuple[str, dict[str, Any]]:
    """better-auth 密码登录 → 同构 JWT → 自动建号落库，返回 (accessToken, user)。

    服务间交互契约（统一验证阶段与 frontend/server 实际实现对账）：
      POST {AUTH_BASE_URL}/api/auth/sign-in/email  json={"email","password"}
        → 2xx 且种下会话 cookie；非 2xx 一律视为凭证错误
      GET  {AUTH_BASE_URL}/api/auth/token（携上方会话 cookie）
        → 2xx，JSON {"token": "<jwt>"}；claims 含 sub/email/name，iss/aud=AUTH_BASE_URL
    better-auth 4xx / 网络失败 → 40001「邮箱或密码错误」（不区分来源，FR-001）。
    """
    try:
        sign_in = await http_client.post(
            f"{settings.auth_base_url}/api/auth/sign-in/email",
            json={"email": email, "password": password},
        )
        sign_in.raise_for_status()
        token_resp = await http_client.get(f"{settings.auth_base_url}/api/auth/token")
        token_resp.raise_for_status()
    except httpx.HTTPError as exc:
        raise BadCredentialsError() from exc

    access_token = _extract_jwt(token_resp)
    # 本地验签取 claims（会校验 exp/iss/aud）；顺带确保已 provision
    claims = await security.decode_token(access_token, security.jwks_client)
    user = await security.provision_user(session, claims)
    return access_token, user_payload(user)
