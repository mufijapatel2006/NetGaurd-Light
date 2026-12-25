from pathlib import Path
from typing import List, Optional, Union
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    PROJECT_NAME: str = "NetGuard-Lite"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    API_V1_STR: str = "/api/v1"

    # PostgreSQL configuration
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres"
    POSTGRES_SERVER: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "netguard_lite"

    DATABASE_URL: Optional[str] = None
    USE_SQLITE_FALLBACK: bool = True
    SQLITE_DB_PATH: str = str(BASE_DIR / "netguard.db")

    # Connection pool configuration
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    DB_POOL_TIMEOUT: int = 30
    DB_ECHO: bool = False

    # Operator authentication
    ADMIN_USERNAME: str = "admin"
    ADMIN_PASSWORD: str = "admin"
    ALLOW_DEV_EMPTY_PASSWORD: bool = True

    # CORS configuration
    BACKEND_CORS_ORIGINS: Union[str, List[str]] = [
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000",
    ]

    @field_validator("BACKEND_CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",") if i.strip()]
        if isinstance(v, list):
            return v
        return []

    def get_database_url(self) -> str:
        """Build database connection string, preferring explicit DATABASE_URL."""
        if self.DATABASE_URL:
            url = self.DATABASE_URL
            # Normalize psycopg2 URLs to psycopg (v3) if psycopg2 is unavailable
            if url.startswith("postgresql+psycopg2://"):
                try:
                    import psycopg2  # noqa: F401
                except ImportError:
                    url = url.replace("postgresql+psycopg2://", "postgresql+psycopg://", 1)
            return url
        return (
            f"postgresql+psycopg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_SERVER}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


settings = Settings()
