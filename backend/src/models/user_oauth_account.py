"""UserOauthAccount 用户第三方绑定（provider + open_id 复合唯一，FR-027）。"""

from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from src.db.base import Base
from src.models.enums import OAuthProvider


class UserOauthAccount(Base):
    __tablename__ = "user_oauth_accounts"
    __table_args__ = (UniqueConstraint("provider", "open_id", name="uq_provider_open_id"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"))
    provider: Mapped[OAuthProvider] = mapped_column(Enum(OAuthProvider, name="oauth_provider"))
    open_id: Mapped[str] = mapped_column(String(255))
    bound_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
