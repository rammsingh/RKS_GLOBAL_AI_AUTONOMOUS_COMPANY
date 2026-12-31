"""Application configuration loaded from environment variables."""

from functools import lru_cache
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized typed configuration for RKS Autonomous Company 1.0."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "RKS Autonomous Company 1.0"
    app_env: str = "development"
    tenant_id: str = "rks-global-internal"
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    frontend_url: str = "http://127.0.0.1:3000"
    cors_origins: str = "http://127.0.0.1:3000,http://localhost:3000"

    # Security
    jwt_secret_key: str = Field(default="dev-only-jwt-secret-change-in-production-32bytes")
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 480
    refresh_token_expire_days: int = 7
    csrf_secret_key: str = Field(default="dev-only-csrf-secret-change-in-production")

    # Database
    database_url: str = "sqlite+aiosqlite:///./rks_autonomous_dev.db"
    sync_database_url: str = "sqlite:///./rks_autonomous_dev.db"

    # Queue & Workers
    redis_url: str = ""
    worker_concurrency: int = 5

    # Hard Budget Governance (INR)
    monthly_budget_target_inr: float = 40000.0
    monthly_budget_hard_limit_inr: float = 50000.0
    budget_warning_inr: float = 25000.0
    budget_review_inr: float = 35000.0
    budget_founder_approval_inr: float = 42500.0
    daily_budget_limit_inr: float = 2500.0

    # AI Model Providers
    gemini_api_key: str = ""
    gemini_flash_model: str = "gemini-2.5-flash"
    gemini_pro_model: str = "gemini-2.5-pro"
    openai_api_key: str = ""
    openai_default_model: str = "gpt-4.1-mini"
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com/v1"
    groq_api_key: str = ""
    groq_default_model: str = "llama-3.3-70b-versatile"
    openrouter_api_key: str = ""
    openrouter_free_model: str = "meta-llama/llama-3.3-70b-instruct:free"
    ollama_base_url: str = ""
    ollama_default_model: str = "llama3.1:8b"

    # External Integrations
    n8n_base_url: str = ""
    n8n_api_key: str = ""
    n8n_webhook_secret: str = ""
    rks_media_studio_base_url: str = ""
    whatsapp_api_url: str = ""
    whatsapp_access_token: str = ""
    whatsapp_phone_number_id: str = ""
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from_email: str = ""
    github_token: str = ""
    github_org: str = ""
    aws_region: str = "ap-south-1"
    aws_s3_bucket: str = ""
    aws_secrets_manager_prefix: str = "rks-autonomous/"
    google_workspace_credentials_path: str = ""
    linkedin_access_token: str = ""
    instagram_access_token: str = ""

    # Observability
    log_level: str = "INFO"
    otel_exporter_otlp_endpoint: str = ""
    enable_prometheus: bool = True

    @property
    def cors_origin_list(self) -> List[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

    @property
    def is_postgres(self) -> bool:
        return self.database_url.startswith("postgresql")


@lru_cache
def get_settings() -> Settings:
    return Settings()
