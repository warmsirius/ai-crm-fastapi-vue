"""测试夹具：JWKS mock（Ed25519 密钥自建 JWKS）+ 临时 PostgreSQL。"""

import os
import time
from collections.abc import AsyncIterator

import httpx
import pytest
import src.models  # noqa: F401  — 注册全部实体
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from src.core.config import settings
from src.core.security import JWKSClient, b64url_encode
from src.db.base import Base

TEST_KID = "test-kid"


@pytest.fixture
def ed25519_keypair() -> tuple[Ed25519PrivateKey, dict]:
    """临时 Ed25519 密钥对 + 对应 JWKS 文档（模拟 better-auth /api/auth/jwks）。"""
    private_key = Ed25519PrivateKey.generate()
    public_raw = private_key.public_key().public_bytes(
        serialization.Encoding.Raw, serialization.PublicFormat.Raw
    )
    jwks = {
        "keys": [
            {
                "kty": "OKP",
                "crv": "Ed25519",
                "x": b64url_encode(public_raw),
                "kid": TEST_KID,
                "use": "sig",
                "alg": "EdDSA",
            }
        ]
    }
    return private_key, jwks


@pytest.fixture
def jwks_client(ed25519_keypair) -> JWKSClient:
    """可注入 JWKS 客户端：httpx MockTransport 返回自建 JWKS。"""
    _, jwks = ed25519_keypair

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/auth/jwks"
        return httpx.Response(200, json=jwks)

    return JWKSClient(
        "http://auth.test/api/auth/jwks",
        http_client=httpx.AsyncClient(transport=httpx.MockTransport(handler)),
    )


@pytest.fixture
def sign_token(ed25519_keypair):
    """用临时私钥签发测试 JWT（claims 可完全自定义）。"""
    private_key, _ = ed25519_keypair

    def _sign(claims: dict, kid: str = TEST_KID) -> str:
        header = {"alg": "EdDSA", "typ": "JWT", "kid": kid}

        def enc(obj: dict) -> str:
            import json

            return b64url_encode(json.dumps(obj, separators=(",", ":")).encode())

        signing_input = f"{enc(header)}.{enc(claims)}"
        signature = private_key.sign(signing_input.encode())
        from src.core.security import b64url_encode as _b64

        return f"{signing_input}.{_b64(signature)}"

    return _sign


@pytest.fixture
def valid_claims() -> dict:
    """默认合法 claims（iss/aud 与 settings 一致）。"""
    now = int(time.time())
    return {
        "sub": "user-1",
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "iat": now,
        "exp": now + 300,
    }


@pytest.fixture
async def db_session() -> AsyncIterator[AsyncSession]:
    """临时 PostgreSQL：DATABASE_URL 环境变量指定（本地默认连 5432）。

    每个测试独立建表/清库（drop_all + create_all），互不污染。
    """
    url = os.environ.get("DATABASE_URL", settings.database_url)
    engine = create_async_engine(url, pool_pre_ping=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as session:
        yield session
    await engine.dispose()
