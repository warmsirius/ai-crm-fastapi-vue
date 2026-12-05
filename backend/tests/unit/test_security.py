"""JWT 签发/验签往返测试（签名 → 验证 → 过期 40102）。"""

import time

import pytest
from src.core.exceptions import ExpiredTokenError, InvalidTokenError
from src.core.security import JWKSClient, decode_token


async def test_roundtrip(jwks_client, sign_token, valid_claims):
    claims = await decode_token(sign_token(valid_claims), jwks_client)
    assert claims["sub"] == "user-1"


async def test_expired_token_returns_40102(jwks_client, sign_token, valid_claims):
    expired = {**valid_claims, "exp": int(time.time()) - 10}
    with pytest.raises(ExpiredTokenError) as exc_info:
        await decode_token(sign_token(expired), jwks_client)
    assert exc_info.value.code == 40102


async def test_bad_signature_returns_40101(jwks_client, valid_claims):
    """换一把私钥签名 → 验签失败 40101。"""
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    forged = Ed25519PrivateKey.generate()
    header = '{"alg":"EdDSA","typ":"JWT","kid":"test-kid"}'
    import json

    payload = json.dumps(valid_claims, separators=(",", ":"))
    from src.core.security import b64url_encode

    signing_input = f"{b64url_encode(header.encode())}.{b64url_encode(payload.encode())}"
    token = f"{signing_input}.{b64url_encode(forged.sign(signing_input.encode()))}"
    with pytest.raises(InvalidTokenError) as exc_info:
        await decode_token(token, jwks_client)
    assert exc_info.value.code == 40101


async def test_wrong_issuer_returns_40101(jwks_client, sign_token, valid_claims):
    claims = {**valid_claims, "iss": "http://evil.example"}
    with pytest.raises(InvalidTokenError):
        await decode_token(sign_token(claims), jwks_client)


async def test_unknown_kid_triggers_refetch_then_40101(jwks_client, sign_token, valid_claims):
    """未知 kid：先重拉一次 JWKS，仍无此 kid → 40101。"""
    fetched = []

    async def spy_fetch():
        fetched.append(1)
        await JWKSClient.fetch(jwks_client)

    jwks_client.fetch = spy_fetch  # type: ignore[method-assign]
    with pytest.raises(InvalidTokenError):
        await decode_token(sign_token(valid_claims, kid="rotated-kid"), jwks_client)
    assert len(fetched) == 1  # 恰好重拉一次
