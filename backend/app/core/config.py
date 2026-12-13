"""
Configuration settings for IT Management Suite
संपूर्ण सॉफ्टवेअरचे कॉन्फिगरेशन यथे आहे
"""
from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings
from pydantic import AnyHttpUrl


class Settings(BaseSettings):
    # Application
    APP_NAME: str = "IT Management Suite"
    APP_VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = "your-super-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/it_management"
    DATABASE_POOL_SIZE: int = 20
    DATABASE_MAX_OVERFLOW: int = 10

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"

    # CORS
    BACKEND_CORS_ORIGINS: List[AnyHttpUrl] = [
        "http://localhost:3000",
        "http://localhost:5173",
    ]

    # Monitoring
    MONITORING_INTERVAL_SECONDS: int = 60
    ALERT_CHECK_INTERVAL_SECONDS: int = 30

    # Agent
    AGENT_PORT: int = 8080
    AGENT_HEARTBEAT_INTERVAL: int = 30

    # Email
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    EMAIL_FROM: str = "noreply@itmanagement.com"

    # Telegram
    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_CHAT_ID: str = ""

    # Microsoft Teams
    TEAMS_WEBHOOK_URL: str = ""

    # Windows/AD
    DEFAULT_DOMAIN: str = ""
    AD_SERVER: str = ""
    AD_USERNAME: str = ""
    AD_PASSWORD: str = ""

    # WSUS
    WSUS_SERVER: str = ""
    WSUS_PORT: int = 8530

    # SNMP
    SNMP_COMMUNITY: str = "public"
    SNMP_VERSION: str = "2c"

    # File Storage
    UPLOAD_DIR: str = "./uploads"
    MAX_FILE_SIZE: int = 100 * 1024 * 1024  # 100MB

    class Config:
        case_sensitive = True
        env_file = ".env"


@lru_cache()
def get_settings() -> Settings:
    return Settings()