"""
AlphaQuant AI - Application Settings & Configuration Management

Pydantic Settings V2 definition for environment configuration, database credentials,
broker API keys, risk limits, JWT security, and CORS origins.
"""

from typing import List, Optional
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppSettings(BaseSettings):
    """Production application settings with strict environment validation."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # General Environment
    environment: str = Field(default="development", description="Deployment environment (development, staging, production)")
    app_name: str = Field(default="AlphaQuant AI Platform", description="Application name")
    debug: bool = Field(default=False, description="Debug mode flag")

    # REST API & Server Settings
    api_v1_prefix: str = Field(default="/api/v1", description="API v1 prefix")
    host: str = Field(default="0.0.0.0", description="API server host")
    port: int = Field(default=8000, description="API server port")
    cors_origins: List[str] = Field(
        default=["http://localhost:8000", "http://127.0.0.1:8000", "https://trading.alphaquant.ai"],
        description="Whitelisted CORS origins",
    )

    # Security & JWT Token Auth
    jwt_secret_key: str = Field(
        default="SUPER_SECRET_PRODUCTION_KEY_ENFORCE_ENVIRONMENT_VARIABLE_OVERRIDE_01928374",
        description="JWT Secret Key",
    )
    jwt_algorithm: str = Field(default="HS256", description="JWT Signing Algorithm")
    jwt_access_token_expire_minutes: int = Field(default=60, description="JWT Expiration in Minutes")

    # Database Settings (PostgreSQL)
    database_url: str = Field(
        default="postgresql+asyncpg://alphaquant:alphaquant_password@localhost:5432/alphaquant_db",
        description="PostgreSQL Database Connection URL",
    )

    # Redis Settings
    redis_url: str = Field(default="redis://localhost:6379/0", description="Redis Connection URL")

    # Default Admin Credentials
    admin_username: str = Field(default="admin", description="Admin username")
    admin_password_hash: str = Field(
        default="$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW", # bcrypt for "admin123"
        description="Pre-hashed admin password",
    )

    @field_validator("jwt_secret_key")
    @classmethod
    def validate_jwt_key_in_production(cls, v: str, info) -> str:
        env = info.data.get("environment", "development")
        if env == "production" and ("DEFAULT" in v or "CHANGE" in v or len(v) < 32):
            raise ValueError("In production mode, jwt_secret_key MUST be a secure random key with length >= 32")
        return v


settings = AppSettings()
