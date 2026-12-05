"""FastAPI 应用入口（T020）：异常处理器 + /api/v1 路由 + 健康检查。

本地运行：`uv run uvicorn src.main:app --reload`
"""

from fastapi import FastAPI

from src.api import api_router
from src.core.exceptions import register_exception_handlers


def create_app() -> FastAPI:
    app = FastAPI(title="CRM 业务后端")
    register_exception_handlers(app)
    app.include_router(api_router, prefix="/api/v1")

    @app.get("/health", tags=["meta"])
    async def health() -> dict[str, str]:
        # compose 健康检查用：返回 200 即存活，不走鉴权
        return {"status": "ok"}

    return app


app = create_app()
