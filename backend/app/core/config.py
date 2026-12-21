from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    database_url: str
    secret_key: str = Field(min_length=32)
    cors_origins: str = "http://localhost:5173"
    cookie_secure: bool = True
    session_hours: int = 16
    report_timezone: str = "Africa/Addis_Ababa"
    reset_approval_on_edit: bool = True
    frontend_dist: str = ""
    max_body_bytes: int = 64 * 1024
    history_purge_key: str = ""

    seed_password_mkhotela: str = "MKHotel2250"
    seed_password_mkhotelb: str = "12345678u1"
    seed_password_mkhotelc: str = "12345678u2"
    seed_password_mkhoteld: str = "12345678u3"

    @field_validator("database_url")
    @classmethod
    def use_psycopg(cls, value: str) -> str:
        for prefix in ("postgres://", "postgresql://"):
            if value.startswith(prefix):
                return "postgresql+psycopg://" + value[len(prefix):]
        return value

    @property
    def origins(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
