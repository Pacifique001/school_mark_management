from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
from typing import Optional


class Settings(BaseSettings):
    PROJECT_NAME: str = "TTC SAVE Academic System"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    # Security
    SECRET_KEY: str = Field(default="dev_secret_key_change_in_production_min_32_chars_long_12345")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    MAX_LOGIN_ATTEMPTS: int = 5
    LOCKOUT_MINUTES: int = 15

    # Database
    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://ttc_admin:ttc_secure_password_2026@localhost:5433/ttc_save_db"
    )
    LOCAL_DATABASE_URL: Optional[str] = None

    # Storage
    FILE_STORAGE_PATH: str = "/data/storage"
    MAX_UPLOAD_SIZE_MB: int = 25

    # School Defaults
    SCHOOL_CODE: str = "221311"
    SCHOOL_NAME: str = "TTC SAVE"
    ACADEMIC_YEAR: str = "2026/2027"

    # CORS (comma-separated URLs, e.g. https://ttc-save.vercel.app)
    CORS_ORIGINS: str = ""
    FRONTEND_URL: str = "https://school-mark-management-phi.vercel.app"

    # Email / SMTP Notifications
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: int = 587
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    SMTP_FROM_EMAIL: str = "ttcsave48@gmail.com"
    SMTP_USE_TLS: bool = True

    # Neon Services (provisioned via `neon deploy`)
    DATABASE_URL_UNPOOLED: Optional[str] = None
    NEON_BRANCH: Optional[str] = None
    NEON_BRANCH_ID: Optional[str] = None
    NEON_FUNCTION_HOST_SUFFIX: Optional[str] = None
    NEON_REALTIME_URL: Optional[str] = None
    NEON_REALTIME_SECRET: Optional[str] = None
    AWS_ACCESS_KEY_ID: Optional[str] = None
    AWS_SECRET_ACCESS_KEY: Optional[str] = None
    AWS_ENDPOINT_URL_S3: Optional[str] = None
    AWS_REGION: str = "us-east-2"
    NEON_STORAGE_BUCKET: str = "uploads"
    NEON_AI_GATEWAY_TOKEN: Optional[str] = None
    NEON_AI_GATEWAY_BASE_URL: Optional[str] = None

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
