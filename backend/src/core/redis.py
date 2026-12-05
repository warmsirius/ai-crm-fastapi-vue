"""Redis 客户端（T011）：redis-py asyncio，模块级单例 + 依赖注入。"""

from collections.abc import AsyncIterator

import redis.asyncio as redis

from src.core.config import settings

_client: redis.Redis | None = None


def get_redis_client() -> redis.Redis:
    global _client
    if _client is None:
        _client = redis.from_url(settings.redis_url)
    return _client


async def get_redis() -> AsyncIterator[redis.Redis]:
    """FastAPI 依赖：共享连接池的客户端（随应用生命周期关闭，见 main.py）。"""
    yield get_redis_client()


async def close_redis() -> None:
    """应用关闭时释放连接池。"""
    global _client
    if _client is not None:
        await _client.aclose()
        _client = None
