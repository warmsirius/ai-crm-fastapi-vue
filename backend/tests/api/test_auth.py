"""US1 接口测试（T019）：认证端点 + provisioning + 菜单可见性（contracts §1）。"""

import time
from collections.abc import AsyncIterator
from typing import Any, Callable

import httpx
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from src.api.auth import better_auth_client
from src.core import security
from src.core.config import settings
from src.core.seed import SUPER_ADMIN_ROLE_CODE, seed
from src.db import get_session
from src.main import create_app
from src.models import Menu, Permission, Role, Status, User, role_permission, user_role

ALL_PERMISSION_CODES = [
    "system:dict",
    "system:menu",
    "system:permission",
    "system:role",
    "system:user",
]


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def claims(valid_claims: dict, *, sub: str, email: str, name: str, **extra: Any) -> dict:
    """better-auth JWT claims（设计收紧：必含 email/name）。"""
    return {**valid_claims, "sub": sub, "email": email, "name": name, **extra}


@pytest.fixture
def app(jwks_client, monkeypatch) -> Any:
    monkeypatch.setattr(security, "jwks_client", jwks_client)  # get_current_user 用模块级单例
    return create_app()


@pytest.fixture
async def client(app, db_session) -> AsyncIterator[AsyncClient]:
    async def override_session() -> AsyncIterator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_session] = override_session
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as async_client:
        yield async_client


@pytest.fixture
async def seeded(db_session: AsyncSession) -> None:
    """seed 角色/权限点/菜单（超管用户行已移除，由首次登录 provisioning 落库）。"""
    await seed(db_session)
    await db_session.commit()


def install_better_auth(app: Any, handler: Callable) -> None:
    """注入 MockTransport 替身 better-auth 客户端（契约见 auth_service docstring）。"""

    async def override() -> AsyncIterator[httpx.AsyncClient]:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as mock_client:
            yield mock_client

    app.dependency_overrides[better_auth_client] = override


def better_auth_handler(
    sign_token: Callable,
    valid_claims: dict,
    *,
    sign_in_status: int = 200,
    token_status: int = 200,
    fail_network: bool = False,
) -> Callable:
    """Mock better-auth：sign-in（种会话 cookie）+ token（返回 {"token": jwt}）。"""
    seen: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        if fail_network:
            raise httpx.ConnectError("connection refused")
        seen["cookie"] = request.headers.get("cookie", "")
        if request.url.path == "/api/auth/sign-in/email":
            return httpx.Response(
                sign_in_status,
                json={"user": {"id": "u-1"}},
                headers={"set-cookie": "better-auth.session_token=tok; Path=/; HttpOnly"},
            )
        if request.url.path == "/api/auth/token":
            jwt = sign_token(
                claims(valid_claims, sub="u-1", email="admin@crm.local", name="超级管理员")
            )
            return httpx.Response(token_status, json={"token": jwt})
        return httpx.Response(404)

    handler.seen = seen  # type: ignore[attr-defined]
    return handler


async def make_user(db_session: AsyncSession, uid: str, email: str, role_code: str = "") -> None:
    db_session.add(User(id=uid, username=email, name=email, status=Status.enabled))
    if role_code:
        role = (await db_session.execute(select(Role).where(Role.code == role_code))).scalar_one()
        await db_session.execute(user_role.insert().values(user_id=uid, role_id=role.id))
    await db_session.commit()


# ---------- /health ----------


async def test_health(client):
    resp = await client.get("/health")
    assert resp.status_code == 200


# ---------- /auth/methods ----------


async def test_methods_defaults(client, monkeypatch):
    monkeypatch.setattr(settings, "google_client_id", "")
    monkeypatch.setattr(settings, "wechat_client_id", "")
    resp = await client.get("/api/v1/auth/methods")
    assert resp.status_code == 200
    assert resp.json()["data"] == {"password": True, "google": False, "wechat": False}


async def test_methods_reflects_env(client, monkeypatch):
    monkeypatch.setattr(settings, "google_client_id", "gid")
    monkeypatch.setattr(settings, "wechat_client_id", "")
    resp = await client.get("/api/v1/auth/methods")
    assert resp.json()["data"] == {"password": True, "google": True, "wechat": False}


# ---------- /auth/login/password ----------


async def test_login_password_success(client, app, db_session, seeded, sign_token, valid_claims):
    handler = better_auth_handler(sign_token, valid_claims)
    install_better_auth(app, handler)
    resp = await client.post(
        "/api/v1/auth/login/password",
        json={"email": "admin@crm.local", "password": "secret"},
    )
    body = resp.json()
    assert resp.status_code == 200
    assert body["code"] == 0
    assert body["data"]["user"] == {
        "id": "u-1",
        "username": "admin@crm.local",
        "name": "超级管理员",
        "status": "enabled",
    }
    assert body["data"]["accessToken"].count(".") == 2
    # 会话 cookie 已携带到 /token 调用
    assert "better-auth.session_token" in handler.seen["cookie"]
    # 自动建号 + 超管角色绑定（admin@crm.local）
    user = await db_session.get(User, "u-1")
    assert user is not None and user.username == "admin@crm.local"
    role = (
        await db_session.execute(select(Role).where(Role.code == SUPER_ADMIN_ROLE_CODE))
    ).scalar_one()
    bound = (
        await db_session.execute(select(user_role).where(user_role.c.user_id == "u-1"))
    ).first()
    assert bound is not None and bound.role_id == role.id


@pytest.mark.parametrize("sign_in_status", [400, 401, 403])
async def test_login_password_any_4xx_same_message(
    client, app, seeded, sign_token, valid_claims, sign_in_status
):
    """凭证错误一律 40001 且不区分账号/密码（FR-001）。"""
    install_better_auth(
        app, better_auth_handler(sign_token, valid_claims, sign_in_status=sign_in_status)
    )
    resp = await client.post(
        "/api/v1/auth/login/password",
        json={"email": "nobody@crm.local", "password": "bad"},
    )
    assert resp.status_code == 400
    assert resp.json()["code"] == 40001
    assert resp.json()["message"] == "邮箱或密码错误"


async def test_login_password_token_endpoint_failure(client, app, seeded, sign_token, valid_claims):
    install_better_auth(app, better_auth_handler(sign_token, valid_claims, token_status=401))
    resp = await client.post(
        "/api/v1/auth/login/password",
        json={"email": "admin@crm.local", "password": "secret"},
    )
    assert resp.status_code == 400
    assert resp.json()["code"] == 40001


async def test_login_password_network_error(client, app, seeded, sign_token, valid_claims):
    install_better_auth(app, better_auth_handler(sign_token, valid_claims, fail_network=True))
    resp = await client.post(
        "/api/v1/auth/login/password",
        json={"email": "admin@crm.local", "password": "secret"},
    )
    assert resp.status_code == 400
    assert resp.json()["code"] == 40001
    assert resp.json()["message"] == "邮箱或密码错误"


# ---------- /auth/me ----------


async def test_me_requires_token(client):
    resp = await client.get("/api/v1/auth/me")
    assert resp.status_code == 401
    assert resp.json()["code"] == 40101


async def test_me_expired_token(client, seeded, sign_token, valid_claims):
    expired = claims(
        valid_claims,
        sub="u-1",
        email="a@crm.local",
        name="A",
        exp=int(time.time()) - 10,
    )
    resp = await client.get("/api/v1/auth/me", headers=bearer(sign_token(expired)))
    assert resp.status_code == 401
    assert resp.json()["code"] == 40102


async def test_me_provisions_first_user_as_admin(
    client, db_session, seeded, sign_token, valid_claims
):
    """业务库首个用户自动建号并绑 super_admin（FR-025 首次登录激活）。"""
    token = sign_token(claims(valid_claims, sub="u-1", email="admin@crm.local", name="超级管理员"))
    resp = await client.get("/api/v1/auth/me", headers=bearer(token))
    data = resp.json()["data"]
    assert data["user"] == {
        "id": "u-1",
        "username": "admin@crm.local",
        "name": "超级管理员",
        "status": "enabled",
    }
    assert data["permissionCodes"] == ALL_PERMISSION_CODES
    tree = data["menus"]
    assert len(tree) == 1
    assert tree[0]["name"] == "系统管理"
    assert tree[0]["parentId"] is None
    assert [child["name"] for child in tree[0]["children"]] == [
        "用户管理",
        "菜单管理",
        "权限管理",
        "角色管理",
        "字典管理",
    ]
    assert all(child["parentId"] == tree[0]["id"] for child in tree[0]["children"])


async def test_me_second_user_provisioned_without_role(
    client, db_session, seeded, sign_token, valid_claims
):
    """第二个用户自动建号但不绑超管角色。"""
    db_session.add(User(id="u-1", username="admin@crm.local", name="超管", status=Status.enabled))
    await db_session.commit()
    token = sign_token(claims(valid_claims, sub="u-2", email="dev@crm.local", name="开发者"))
    resp = await client.get("/api/v1/auth/me", headers=bearer(token))
    data = resp.json()["data"]
    assert data["user"]["username"] == "dev@crm.local"
    assert data["permissionCodes"] == []
    assert (
        await db_session.execute(select(user_role).where(user_role.c.user_id == "u-2"))
    ).first() is None


# ---------- /auth/logout ----------


async def test_logout(client, db_session, sign_token, valid_claims):
    db_session.add(User(id="u-1", username="a@crm.local", name="A", status=Status.enabled))
    await db_session.commit()
    token = sign_token(claims(valid_claims, sub="u-1", email="a@crm.local", name="A"))
    resp = await client.post("/api/v1/auth/logout", headers=bearer(token))
    assert resp.status_code == 200
    assert resp.json()["code"] == 0
    # 未带凭证 → 40101
    resp = await client.post("/api/v1/auth/logout")
    assert resp.status_code == 401
    assert resp.json()["code"] == 40101


# ---------- /menus/my ----------


async def test_menus_my_without_permission(client, db_session, seeded, sign_token, valid_claims):
    """无权限点用户：仅见无权限点绑定的一级菜单，二级全部隐藏。"""
    await make_user(db_session, "u-2", "dev@crm.local")
    token = sign_token(claims(valid_claims, sub="u-2", email="dev@crm.local", name="开发者"))
    resp = await client.get("/api/v1/menus/my", headers=bearer(token))
    tree = resp.json()["data"]
    assert [(menu["name"], menu["children"]) for menu in tree] == [("系统管理", [])]


async def test_menus_my_with_single_permission(
    client, db_session, seeded, sign_token, valid_claims
):
    """角色仅绑 system:user → 只见「用户管理」子菜单。"""
    role = Role(name="用户维护员", code="user_keeper", status=Status.enabled)
    db_session.add(role)
    await db_session.flush()
    perm = (
        await db_session.execute(select(Permission).where(Permission.code == "system:user"))
    ).scalar_one()
    await db_session.execute(
        role_permission.insert().values(role_id=role.id, permission_id=perm.id)
    )
    await make_user(db_session, "u-2", "dev@crm.local")
    await db_session.execute(user_role.insert().values(user_id="u-2", role_id=role.id))
    await db_session.commit()

    token = sign_token(claims(valid_claims, sub="u-2", email="dev@crm.local", name="开发者"))
    resp = await client.get("/api/v1/menus/my", headers=bearer(token))
    tree = resp.json()["data"]
    assert len(tree) == 1
    assert [child["name"] for child in tree[0]["children"]] == ["用户管理"]


async def test_menus_my_disabled_menu_hidden(client, db_session, seeded, sign_token, valid_claims):
    await make_user(db_session, "u-2", "dev@crm.local", role_code=SUPER_ADMIN_ROLE_CODE)
    menu = (await db_session.execute(select(Menu).where(Menu.name == "用户管理"))).scalar_one()
    menu.status = Status.disabled
    await db_session.commit()

    token = sign_token(claims(valid_claims, sub="u-2", email="dev@crm.local", name="开发者"))
    resp = await client.get("/api/v1/menus/my", headers=bearer(token))
    children = resp.json()["data"][0]["children"]
    assert len(children) == 4
    assert "用户管理" not in [child["name"] for child in children]
