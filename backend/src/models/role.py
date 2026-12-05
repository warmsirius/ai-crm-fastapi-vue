"""Role 实体与角色-权限点关联表（data-model.md：name/code 全局唯一）。"""

from sqlalchemy import Column, Enum, ForeignKey, Integer, String, Table
from sqlalchemy.orm import Mapped, mapped_column

from src.db.base import Base
from src.models.enums import Status

# 角色-权限点关联（复合主键即复合唯一，data-model.md RolePermission）
role_permission = Table(
    "role_permission",
    Base.metadata,
    Column("role_id", ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
    Column("permission_id", ForeignKey("permissions.id", ondelete="RESTRICT"), primary_key=True),
)


class Role(Base):
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), unique=True)
    code: Mapped[str] = mapped_column(String(50), unique=True)
    status: Mapped[Status] = mapped_column(Enum(Status, name="status"), default=Status.enabled)
