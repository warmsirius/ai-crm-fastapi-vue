"""Permission 权限点实体（type ∈ menu/button/api，code 全局唯一）。"""

from sqlalchemy import Enum, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from src.db.base import Base
from src.models.enums import PermissionType, Status


class Permission(Base):
    __tablename__ = "permissions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50))
    code: Mapped[str] = mapped_column(String(100), unique=True)
    type: Mapped[PermissionType] = mapped_column(
        Enum(PermissionType, name="permission_type"), default=PermissionType.api
    )
    status: Mapped[Status] = mapped_column(Enum(Status, name="status"), default=Status.enabled)
