"""业务异常与 FastAPI 全局异常处理器（T010，宪法 VI：禁静默失败）。"""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from src.core.envelope import HTTP_CODE_BY_STATUS, HTTP_STATUS_BY_CODE, error_body

logger = logging.getLogger(__name__)


class AppError(Exception):
    """业务异常基类：code 按 contracts/api.md，http_status 缺省时由码表推导。"""

    def __init__(self, message: str, code: int = 50001, http_status: int | None = None):
        self.code = code
        self.message = message
        self.http_status = http_status or HTTP_STATUS_BY_CODE.get(code, 500)
        super().__init__(message)


class InvalidTokenError(AppError):
    """40101 未登录 / 凭证无效。"""

    def __init__(self, message: str = "未登录或凭证无效"):
        super().__init__(message, code=40101, http_status=401)


class ExpiredTokenError(InvalidTokenError):
    """40102 会话已过期。"""

    def __init__(self, message: str = "会话已过期"):
        super().__init__(message)
        self.code = 40102


class PermissionDeniedError(AppError):
    """40301 已登录但无此操作权限。"""

    def __init__(self, message: str = "无此操作权限"):
        super().__init__(message, code=40301, http_status=403)


def register_exception_handlers(app: FastAPI) -> None:
    """在应用启动时注册（T020 的 main.py 调用）。"""

    @app.exception_handler(AppError)
    async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(status_code=exc.http_status, content=error_body(exc.code, exc.message))

    @app.exception_handler(RequestValidationError)
    async def handle_validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(status_code=400, content=error_body(40001, "参数格式错误"))

    @app.exception_handler(StarletteHTTPException)
    async def handle_http(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        code = HTTP_CODE_BY_STATUS.get(exc.status_code, 50001)
        return JSONResponse(status_code=exc.status_code, content=error_body(code, str(exc.detail)))

    @app.exception_handler(Exception)
    async def handle_unhandled(_: Request, exc: Exception) -> JSONResponse:
        # 兜底：记录日志但不向前端暴露任何内部细节
        logger.exception("未处理异常：%s", exc)
        return JSONResponse(status_code=500, content=error_body(50001, "服务器内部错误"))
