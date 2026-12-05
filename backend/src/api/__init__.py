"""API 路由层（contracts/api.md 一一对应）；前缀 /api/v1 在 main.py 挂载。"""

from fastapi import APIRouter

from src.api.auth import router as auth_router
from src.api.menus import router as menus_router

api_router = APIRouter()
api_router.include_router(auth_router, tags=["auth"])
api_router.include_router(menus_router, tags=["menus"])
