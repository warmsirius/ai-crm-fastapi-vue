"""统一响应信封（T010）：{code, message, data}，错误码表见 specs/.../contracts/api.md。"""

from typing import Any

# 业务码 → HTTP 状态码（唯一映射，供 AppError 默认值与 HTTPException 转换共用）
HTTP_STATUS_BY_CODE: dict[int, int] = {
    40001: 400,
    40101: 401,
    40102: 401,
    40301: 403,
    40401: 404,
    40901: 409,
    40902: 409,
    42201: 422,
    50001: 500,
}

HTTP_CODE_BY_STATUS: dict[int, int] = {v: k for k, v in HTTP_STATUS_BY_CODE.items()}


def ok(data: Any = None) -> dict[str, Any]:
    """成功信封。API 层统一返回此结构。"""
    return {"code": 0, "message": "ok", "data": data}


def error_body(code: int, message: str) -> dict[str, Any]:
    """失败信封体（信封 data 恒为 null）。"""
    return {"code": code, "message": message, "data": None}
