"""User 实体与用户-角色关联表（data-model.md：username 全局唯一；password_hash 可空）。"""

import uuid
from datetime import datetime

from sqlalchemy import Column, DateTime, Enum, ForeignKey, String, Table, func
from sqlalchemy.orm import Mapped, mapped_column

from src.db.base import Base
from src.models.enums import Status

# 用户-角色关联（复合主键即复合唯一，data-model.md UserRole）
user_role = Table(
    "user_role",
    Base.metadata,
    Column("user_id", String(36), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("role_id", ForeignKey("roles.id", ondelete="RESTRICT"), primary_key=True),
)


def _default_id() -> str:
    # 业务库自建用户用 uuid；同步 better-auth 用户时直接沿用其 id（见 core/security.py）
    return uuid.uuid4().hex


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_default_id)
    username: Mapped[str] = mapped_column(String(120), unique=True)
    name: Mapped[str] = mapped_column(String(50))
    # 邮箱密码用户标识性哈希（真实密码验证由 better-auth 承担）；纯第三方登录用户为空
    password_hash: Mapped[str | None] = mapped_column(String(255))
    status: Mapped[Status] = mapped_column(Enum(Status, name="status"), default=Status.enabled)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
