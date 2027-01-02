"""Application configuration loaded from environment variables."""

from functools import lru_cache
from typing import List

from pydantic import Field, model_validator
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
    access_token_expire_minutes: int = Field(default=480, ge=5, le=1440)
    refresh_token_expire_days: int = Field(default=7, ge=1, le=90)
    csrf_secret_key: str = Field(default="dev-only-csrf-secret-change-in-production")

    # Database
    database_url: str = "sqlite+aiosqlite:///./rks_autonomous_dev.db"
    sync_database_url: str = "sqlite:///./rks_autonomous_dev.db"

    # Queue & Workers
    redis_url: str = ""
    worker_concurrency: int = Field(default=5, ge=1, le=25)
    poc_allowlist_enabled: bool = False
    poc_allowed_agents: str = "MGT-001,SAL-002,SAL-006,SAL-011,FIN-002"
    poc_enable_support_routing: bool = False

    # Configurable Budget Governance (INR — ENV / AWS Secrets Manager overridable)
    monthly_budget_target_inr: float = Field(default=40000.0, ge=500.0, le=10000000.0)
    monthly_budget_hard_limit_inr: float = Field(default=50000.0, ge=500.0, le=10000000.0)
    monthly_ai_api_limit_inr: float = Field(default=20000.0, ge=100.0, le=10000000.0)
    budget_warning_inr: float = Field(default=25000.0, ge=100.0, le=10000000.0)
    budget_review_inr: float = Field(default=35000.0, ge=100.0, le=10000000.0)
    budget_founder_approval_inr: float = Field(default=42500.0, ge=100.0, le=10000000.0)
    daily_budget_limit_inr: float = Field(default=2500.0, ge=50.0, le=10000000.0)
    budget_allow_limit_override: bool = False
    budget_hard_freeze_enabled: bool = True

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
    def poc_allowed_agent_set(self) -> set[str]:
        allowed = {code.strip().upper() for code in self.poc_allowed_agents.split(",") if code.strip()}
        if self.poc_enable_support_routing:
            allowed.add("SUP-002")
        return allowed

    @property
    def is_postgres(self) -> bool:
        return self.database_url.startswith("postgresql")

    @model_validator(mode="after")
    def _enforce_fail_closed_invariants(self) -> "Settings":
        if not self.budget_allow_limit_override and self.monthly_budget_hard_limit_inr > 50000.0:
            raise ValueError(
                "monthly_budget_hard_limit_inr > 50000 requires BUDGET_ALLOW_LIMIT_OVERRIDE=true via ENV/Secrets."
            )
        # Auto-scale unset sub-thresholds proportionally when only hard limit is customized via ENV
        if "monthly_budget_hard_limit_inr" in self.model_fields_set:
            if "budget_warning_inr" not in self.model_fields_set and self.budget_warning_inr > self.monthly_budget_hard_limit_inr * 0.5:
                self.budget_warning_inr = round(self.monthly_budget_hard_limit_inr * 0.50, 2)
            if "budget_review_inr" not in self.model_fields_set and self.budget_review_inr > self.monthly_budget_hard_limit_inr * 0.7:
                self.budget_review_inr = round(self.monthly_budget_hard_limit_inr * 0.70, 2)
            if "budget_founder_approval_inr" not in self.model_fields_set and self.budget_founder_approval_inr > self.monthly_budget_hard_limit_inr * 0.85:
                self.budget_founder_approval_inr = round(self.monthly_budget_hard_limit_inr * 0.85, 2)
            if "daily_budget_limit_inr" not in self.model_fields_set and self.daily_budget_limit_inr > self.monthly_budget_hard_limit_inr:
                self.daily_budget_limit_inr = round(self.monthly_budget_hard_limit_inr * 0.20, 2)

        if not (
            self.budget_warning_inr
            <= self.budget_review_inr
            <= self.budget_founder_approval_inr
            <= self.monthly_budget_hard_limit_inr
        ):
            raise ValueError(
                "Invalid INR budget hierarchy: require warning <= review <= founder_approval <= hard_limit."
            )
        if self.daily_budget_limit_inr > self.monthly_budget_hard_limit_inr:
            raise ValueError("daily_budget_limit_inr cannot exceed monthly_budget_hard_limit_inr.")
        if self.app_env == "production":
            if "change-in-production" in self.jwt_secret_key or len(self.jwt_secret_key) < 32:
                raise ValueError("Production requires explicit JWT_SECRET_KEY (>=32 chars).")
            if "change-in-production" in self.csrf_secret_key or len(self.csrf_secret_key) < 24:
                raise ValueError("Production requires explicit CSRF_SECRET_KEY (>=24 chars).")
            if "*" in self.cors_origin_list:
                raise ValueError("Wildcard CORS origin is prohibited in production.")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
