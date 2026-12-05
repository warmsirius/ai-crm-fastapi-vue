"""JWT/JWKS 验签（T012）。

依赖清单固定（无 PyJWT/jose），故基于 cryptography 手写最小验签：
支持 EdDSA(Ed25519) 与 RS256/384/512、ES256/384/512；校验 exp/iss/aud。
JWKS 客户端按 kid 缓存公钥，遇未知 kid 重拉一次；http_client 可注入以便测试。
"""

import base64
import json
import time
from typing import Any

import httpx
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec, padding, rsa
from cryptography.hazmat.primitives.asymmetric.ec import EllipticCurvePublicKey
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicKey
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.config import settings
from src.core.exceptions import ExpiredTokenError, InvalidTokenError
from src.core.seed import SUPER_ADMIN_EMAIL, SUPER_ADMIN_ROLE_CODE
from src.db import get_session
from src.models import Role, Status, User, user_role

_HASH_BY_ALG = {
    "RS256": hashes.SHA256(),
    "RS384": hashes.SHA384(),
    "RS512": hashes.SHA512(),
    "ES256": hashes.SHA256(),
    "ES384": hashes.SHA384(),
    "ES512": hashes.SHA512(),  # JWS 规定 ES512 用 P-521
}
_EC_CURVE_BY_CRV = {"P-256": ec.SECP256R1, "P-384": ec.SECP384R1, "P-521": ec.SECP521R1}


def b64url_decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def b64url_encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode()


class JWKSClient:
    """按 kid 缓存 JWKS 公钥；遇未知 kid 重拉一次（research.md D1）。"""

    def __init__(self, url: str, http_client: httpx.AsyncClient | None = None):
        self.url = url
        self._client = http_client or httpx.AsyncClient(timeout=5)
        self._keys: dict[str | None, Any] = {}

    async def fetch(self) -> None:
        """拉取 JWKS 并解析为 cryptography 公钥；测试可覆盖本方法或注入 MockTransport。"""
        resp = await self._client.get(self.url)
        resp.raise_for_status()
        self._keys = {jwk.get("kid"): load_jwk(jwk) for jwk in resp.json()["keys"]}

    async def get_key(self, kid: str | None) -> Any:
        if kid not in self._keys:
            await self.fetch()  # 未知 kid → 缓存未命中，重拉一次
        if kid not in self._keys:
            raise InvalidTokenError("未知的签名密钥")
        return self._keys[kid]


def load_jwk(jwk: dict[str, Any]) -> Any:
    """JWK → cryptography 公钥。"""
    kty = jwk["kty"]
    if kty == "OKP" and jwk.get("crv") == "Ed25519":
        return Ed25519PublicKey.from_public_bytes(b64url_decode(jwk["x"]))
    if kty == "RSA":
        n = int.from_bytes(b64url_decode(jwk["n"]), "big")
        e = int.from_bytes(b64url_decode(jwk["e"]), "big")
        return rsa.RSAPublicNumbers(e, n).public_key()
    if kty == "EC":
        curve = _EC_CURVE_BY_CRV[jwk["crv"]]()
        x = int.from_bytes(b64url_decode(jwk["x"]), "big")
        y = int.from_bytes(b64url_decode(jwk["y"]), "big")
        return ec.EllipticCurvePublicNumbers(x, y, curve).public_key()
    raise InvalidTokenError("不支持的密钥类型")


def _verify_signature(signing_input: bytes, signature: bytes, alg: str, key: Any) -> None:
    try:
        if alg == "EdDSA" and isinstance(key, Ed25519PublicKey):
            key.verify(signature, signing_input)
        elif alg in _HASH_BY_ALG and isinstance(key, RSAPublicKey):
            key.verify(signature, signing_input, padding.PKCS1v15(), _HASH_BY_ALG[alg])
        elif alg in _HASH_BY_ALG and isinstance(key, EllipticCurvePublicKey):
            half = len(signature) // 2
            der = encode_dss_signature(
                int.from_bytes(signature[:half], "big"),
                int.from_bytes(signature[half:], "big"),
            )
            key.verify(der, signing_input, ec.ECDSA(_HASH_BY_ALG[alg]))
        else:
            raise InvalidTokenError("不支持的签名算法")
    except InvalidTokenError:
        raise
    except Exception as exc:
        raise InvalidTokenError("签名验证失败") from exc


async def decode_token(token: str, jwks: JWKSClient) -> dict[str, Any]:
    """验签并校验 exp/iss/aud，返回 payload；失败抛 InvalidTokenError/ExpiredTokenError。"""
    parts = token.split(".")
    if len(parts) != 3:
        raise InvalidTokenError("凭证格式无效")
    header_b64, payload_b64, signature_b64 = parts
    try:
        header = json.loads(b64url_decode(header_b64))
        claims = json.loads(b64url_decode(payload_b64))
        signature = b64url_decode(signature_b64)
    except (ValueError, json.JSONDecodeError) as exc:
        raise InvalidTokenError("凭证格式无效") from exc

    alg = header.get("alg", "")
    key = await jwks.get_key(header.get("kid"))
    _verify_signature(f"{header_b64}.{payload_b64}".encode(), signature, alg, key)

    exp = claims.get("exp")
    if not isinstance(exp, (int, float)) or exp < time.time():
        raise ExpiredTokenError()
    if claims.get("iss") != settings.jwt_issuer:
        raise InvalidTokenError("签发者不匹配")
    aud = claims.get("aud")
    aud_list = aud if isinstance(aud, list) else [aud]
    if settings.jwt_audience not in aud_list:
        raise InvalidTokenError("受众不匹配")
    return claims


# better-auth 签发的 JWT 经此验签后换业务库用户（无独立 JWT 库）
_bearer_scheme = HTTPBearer(auto_error=False)
# 模块级单例：auth_service 复用同一 JWKS 源；测试经 monkeypatch 替换本属性
jwks_client = JWKSClient(settings.auth_jwks_url)


async def provision_user(session: AsyncSession, claims: dict[str, Any]) -> User:
    """自动建号（FR-025 首次登录激活）：id=sub，username=email claim，name=name claim。

    超管账号由 better-auth 侧引导创建，业务库不预建行；email=admin@crm.local
    或业务库首个用户 → 绑定 seed 的 super_admin 角色（seed 未跑时角色缺失则跳过绑定）。
    """
    sub = str(claims.get("sub") or "")
    email = str(claims.get("email") or sub)
    name = str(claims.get("name") or email)
    user = await session.get(User, sub)
    if user is not None:
        return user
    is_first = (await session.execute(select(func.count()).select_from(User))).scalar_one() == 0
    user = User(id=sub, username=email, name=name, status=Status.enabled)
    session.add(user)
    if email == SUPER_ADMIN_EMAIL or is_first:
        role = (
            await session.execute(select(Role).where(Role.code == SUPER_ADMIN_ROLE_CODE))
        ).scalar_one_or_none()
        if role is not None:
            await session.execute(user_role.insert().values(user_id=sub, role_id=role.id))
    await session.commit()
    return user


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    session: AsyncSession = Depends(get_session),
) -> User:
    """Bearer JWT → 业务库 User（无则自动建号）；无效/过期/停用 → 40101/40102。"""
    if credentials is None:
        raise InvalidTokenError()
    claims = await decode_token(credentials.credentials, jwks_client)
    # sub = better-auth 用户 id，即业务库 User.id（设计收紧：不再按 username 兜底匹配）
    sub = str(claims.get("sub") or "")
    if not sub:
        raise InvalidTokenError()
    user = await session.get(User, sub)
    if user is None:
        user = await provision_user(session, claims)
    if user.status is not Status.enabled:
        raise InvalidTokenError()
    return user
