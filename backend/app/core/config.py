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
    deepseek_api_key: str
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-flash"
    embedding_api_key: str
    embedding_base_url: str
    embedding_model: str = "BAAI/bge-m3"
    embedding_dim: int = 1024
    whisper_model_path: str = "small"
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:8000", "http://127.0.0.1:8000"]

    @model_validator(mode="after")
    def reject_local_cors_in_production(self):
        if self.environment == "production" and any("localhost" in origin or "127.0.0.1" in origin for origin in self.cors_origins):
            raise ValueError("Production CORS_ORIGINS must not include localhost or 127.0.0.1")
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
