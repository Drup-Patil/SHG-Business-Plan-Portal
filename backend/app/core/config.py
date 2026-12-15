from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment config. Business thresholds/defaults live in the `setting` table, not here."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "demo"
    demo_mode: bool = True
    demo_otp: str = "123456"
    seed_demo_password: str = "Demo@1234"  # shown on the login page only in demo mode
    database_url: str = "postgresql+psycopg://shg:change-me@localhost:5432/shg_portal"
    jwt_secret: str = "change-me"
    jwt_access_minutes: int = 30
    jwt_refresh_days: int = 7
    otp_ttl_minutes: int = 5
    otp_max_attempts: int = 5  # FR-1.5
    otp_lock_minutes: int = 15  # FR-1.5
    otp_rate_per_hour: int = 5  # BRD API conventions
    field_encryption_key: str = ""
    cors_origins: str = "http://localhost:5173"
    storage_dir: str = "/app/storage"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
