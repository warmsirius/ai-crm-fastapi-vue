"""DictType / DictItem 字典实体（code 均全局唯一，FR-021）。"""

from sqlalchemy import Enum, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from src.db.base import Base
from src.models.enums import Status


class DictType(Base):
    __tablename__ = "dict_types"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50))
    code: Mapped[str] = mapped_column(String(50), unique=True)
    status: Mapped[Status] = mapped_column(Enum(Status, name="status"), default=Status.enabled)


class DictItem(Base):
    __tablename__ = "dict_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    dict_type_id: Mapped[int] = mapped_column(ForeignKey("dict_types.id", ondelete="RESTRICT"))
    name: Mapped[str] = mapped_column(String(50))
    code: Mapped[str] = mapped_column(String(50), unique=True)
    sort: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[Status] = mapped_column(Enum(Status, name="status"), default=Status.enabled)
