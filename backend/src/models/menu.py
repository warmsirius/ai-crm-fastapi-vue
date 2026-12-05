"""Menu 菜单实体（树形最多两级——两级限制为应用层校验，FR-018）。"""

from sqlalchemy import Enum, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from src.db.base import Base
from src.models.enums import Status


class Menu(Base):
    __tablename__ = "menus"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    # 空 = 一级菜单；非空 = 二级菜单（DB 层 RESTRICT 阻止删除仍被引用的父菜单）
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("menus.id", ondelete="RESTRICT"))
    name: Mapped[str] = mapped_column(String(50))
    sort: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[Status] = mapped_column(Enum(Status, name="status"), default=Status.enabled)
    # 菜单可见性由对应权限点控制（FR-019），可空
    permission_id: Mapped[int | None] = mapped_column(
        ForeignKey("permissions.id", ondelete="RESTRICT")
    )
