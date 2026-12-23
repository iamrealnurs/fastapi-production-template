import re
from functools import lru_cache
from typing import Literal
from urllib.parse import quote

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "FastAPI Production Template"
    app_version: str = "0.1.0"

    environment: Literal[
        "development",
        "testing",
        "production",
    ] = "development"

    debug: bool = False
    api_prefix: str = "/api/v1"
    enable_docs: bool = True

    domain: str = "localhost"

    web_host: str = "0.0.0.0"
    web_port: int = Field(default=8000, ge=1, le=65535)
    web_workers: int = Field(default=1, ge=1)

    secret_key: SecretStr
    jwt_algorithm: Literal["HS256"] = "HS256"

    access_token_expire_minutes: int = Field(
        default=30,
        gt=0,
    )

    refresh_token_expire_days: int = Field(
        default=7,
        gt=0,
    )

    allowed_hosts: list[str] = Field(
        default_factory=lambda: [
            "localhost",
            "127.0.0.1",
        ]
    )

    cors_allowed_origins: list[str] = Field(
        default_factory=list,
    )

    postgres_host: str = "db"
    postgres_port: int = 5432
    postgres_db: str = "fastapi"
    postgres_user: str = "fastapi"
    postgres_password: SecretStr

    db_pool_size: int = Field(default=5, ge=1)
    db_max_overflow: int = Field(default=10, ge=0)

    redis_host: str = "redis"
    redis_port: int = 6379
    redis_password: SecretStr

    redis_cache_db: int = 0
    redis_celery_broker_db: int = 1
    redis_celery_result_db: int = 2

    celery_worker_concurrency: int = Field(
        default=2,
        ge=1,
    )

    celery_task_soft_time_limit: int = 240
    celery_task_time_limit: int = 300

    log_level: Literal[
        "DEBUG",
        "INFO",
        "WARNING",
        "ERROR",
        "CRITICAL",
    ] = "INFO"

    log_format: Literal["text", "json"] = "text"

    smtp_host: str = "mailpit"
    smtp_port: int = 1025
    smtp_user: str = ""
    smtp_password: SecretStr = SecretStr("")
    smtp_use_tls: bool = False
    email_from: str = "noreply@example.com"

    @property
    def database_url(self) -> URL:
        return URL.create(
            drivername="postgresql+asyncpg",
            username=self.postgres_user,
            password=self.postgres_password.get_secret_value(),
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )

    def build_redis_url(self, database: int) -> str:
        password = quote(
            self.redis_password.get_secret_value(),
            safe="",
        )

        return f"redis://:{password}" f"@{self.redis_host}:{self.redis_port}/{database}"

    @property
    def redis_url(self) -> str:
        return self.build_redis_url(
            self.redis_cache_db,
        )

    @property
    def celery_broker_url(self) -> str:
        return self.build_redis_url(
            self.redis_celery_broker_db,
        )

    @property
    def celery_result_backend(self) -> str:
        return self.build_redis_url(
            self.redis_celery_result_db,
        )

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @model_validator(mode="after")
    def validate_production_settings(self) -> "Settings":
        if not self.is_production:
            return self

        if self.debug:
            raise ValueError("DEBUG must be disabled in production.")

        self.domain = self.domain.strip().lower()

        domain_pattern = (
            r"(?=.{1,253}$)"
            r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+"
            r"[a-z](?:[a-z0-9-]{0,61}[a-z0-9])?"
        )

        if not re.fullmatch(domain_pattern, self.domain):
            raise ValueError("DOMAIN must be a valid public DNS hostname.")

        if self.domain == "example.com" or self.domain.endswith(".example.com"):
            raise ValueError("Replace the example DOMAIN before production deployment.")

        self.allowed_hosts = list(
            dict.fromkeys(
                [
                    *self.allowed_hosts,
                    self.domain,
                    "localhost",
                    "127.0.0.1",
                ]
            )
        )

        if len(self.secret_key.get_secret_value()) < 64:
            raise ValueError(
                "Production SECRET_KEY must contain " "at least 64 characters."
            )

        for name, secret in (
            ("POSTGRES_PASSWORD", self.postgres_password),
            ("REDIS_PASSWORD", self.redis_password),
        ):
            value = secret.get_secret_value()

            if len(value) < 24 or value == "CHANGE_ME":
                raise ValueError(
                    f"{name} must contain a strong " "production password."
                )

        if "*" in self.allowed_hosts:
            raise ValueError("Wildcard ALLOWED_HOSTS is forbidden " "in production.")

        if "*" in self.cors_allowed_origins:
            raise ValueError("Wildcard CORS origins are forbidden " "in production.")

        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
