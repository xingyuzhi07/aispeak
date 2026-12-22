from functools import lru_cache
from pydantic import AnyHttpUrl, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: str = "development"
    supabase_url: AnyHttpUrl
    supabase_publishable_key: str
    supabase_secret_key: str
    database_url: str
    redis_url: str = "redis://localhost:6379"
    moss_api_key: str
    moss_ws_url: str = "wss://api.mosi.cn/v1/realtime"
    moss_model: str = "moss-live-1.1"
    # Female examiner voice (documented MOSS voice 暖暖). Keep in sync with the frontend portrait.
    moss_voice_name: str = "6c3152b1-1d4f-4e49-ade3-09f447712fec"
    deepseek_api_key: str
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-flash"
    embedding_api_key: str
    embedding_base_url: str
    embedding_model: str = "BAAI/bge-m3"
    embedding_dim: int = 1024
    whisper_model_path: str = "small"
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:8000", "http://127.0.0.1:8000"]
    smtp_host: str | None = None
    smtp_port: int = 465
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_from_email: str | None = None
    smtp_from_name: str = "AISpeak 爱说"
    smtp_use_ssl: bool = True
    smtp_starttls: bool = True
    trust_proxy_headers: bool = False
    email_code_ttl_seconds: int = 600
    email_code_resend_cooldown_seconds: int = 60
    email_code_max_attempts: int = 5
    email_code_hourly_limit: int = 5
    unverified_account_cleanup_days: int = 7
    daily_analysis_limit: int = 100
    daily_realtime_ms_limit: int = 3_600_000

    @property
    def smtp_configured(self) -> bool:
        return bool(self.smtp_host and self.smtp_username and self.smtp_password and (self.smtp_from_email or self.smtp_username))

    @model_validator(mode="after")
    def reject_local_cors_in_production(self):
        if self.environment == "production" and any("localhost" in origin or "127.0.0.1" in origin for origin in self.cors_origins):
            raise ValueError("Production CORS_ORIGINS must not include localhost or 127.0.0.1")
        if self.environment == "production" and self.smtp_configured and not (self.smtp_use_ssl or self.smtp_starttls):
            raise ValueError("Production SMTP must use SSL or STARTTLS")
        return self

    @property
    def supabase_issuer(self) -> str:
        return f"{str(self.supabase_url).rstrip('/')}/auth/v1"

    @property
    def supabase_jwks_url(self) -> str:
        return f"{self.supabase_issuer}/.well-known/jwks.json"

@lru_cache
def get_settings() -> Settings:
    return Settings()
