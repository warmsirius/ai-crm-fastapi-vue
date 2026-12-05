"""全部实体汇总：alembic env.py / seed / 测试 import 本包即可注册全部表。"""

from src.models.dict import DictItem, DictType
from src.models.enums import OAuthProvider, PermissionType, Status
from src.models.menu import Menu
from src.models.permission import Permission
from src.models.role import Role, role_permission
from src.models.user import User, user_role
from src.models.user_oauth_account import UserOauthAccount

__all__ = [
    "DictItem",
    "DictType",
    "Menu",
    "OAuthProvider",
    "Permission",
    "PermissionType",
    "Role",
    "Status",
    "User",
    "UserOauthAccount",
    "role_permission",
    "user_role",
]
