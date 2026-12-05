"""共享枚举（DB 原生 ENUM 类型，snake_case，宪法 V）。"""

import enum


class Status(str, enum.Enum):
    enabled = "enabled"
    disabled = "disabled"


class PermissionType(str, enum.Enum):
    menu = "menu"
    button = "button"
    api = "api"


class OAuthProvider(str, enum.Enum):
    google = "google"
    wechat = "wechat"
