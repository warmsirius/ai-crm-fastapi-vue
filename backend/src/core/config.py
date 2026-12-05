"""全局配置（T008）：pydantic-settings，读环境变量与根级 .env。"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        # 根目录 .env（../.env）与 backend/.env 均读取；真实环境变量优先级更高
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    env: str = "dev"
    database_url: str = "postgresql+asyncpg://crm:crm@localhost:5432/crm"
    redis_url: str = "redis://localhost:6379/0"
    # better-auth 对外 baseURL（JWT 的 iss/aud 默认与其一致）
    auth_base_url: str = "http://localhost:3000"
    auth_jwks_url: str = ""
    jwt_issuer: str = ""
    jwt_audience: str = ""
    # 第三方登录平台 clientId（留空 = 未启用该方式；secret 由 better-auth 侧持有，backend 无需）
    google_client_id: str = ""
    wechat_client_id: str = ""

    def model_post_init(self, __context) -> None:  # noqa: N805
        # 未显式配置时，JWKS 地址与 iss/aud 均派生自 auth_base_url
        if not self.auth_jwks_url:
            self.auth_jwks_url = f"{self.auth_base_url}/api/auth/jwks"
        if not self.jwt_issuer:
            self.jwt_issuer = self.auth_base_url
        if not self.jwt_audience:
            self.jwt_audience = self.auth_base_url


settings = Settings()
