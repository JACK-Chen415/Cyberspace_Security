from __future__ import annotations

from functools import cached_property
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: str = Field(default="development", alias="GUARDFLOW_ENV")
    database_url: str = Field(default="sqlite:///./guardflow.db", alias="GUARDFLOW_DATABASE_URL")
    cors_origins_raw: str = Field(
        default="http://127.0.0.1:5173,http://localhost:5173,http://127.0.0.1:5174,http://localhost:5174",
        alias="GUARDFLOW_CORS_ORIGINS",
    )
    api_token: str = Field(default="", alias="GUARDFLOW_API_TOKEN")
    api_keys_raw: str = Field(default="", alias="GUARDFLOW_API_KEYS")
    trusted_hosts_raw: str = Field(default="", alias="GUARDFLOW_TRUSTED_HOSTS")
    openai_compat_base_url: str = Field(default="", alias="OPENAI_COMPAT_BASE_URL")
    openai_compat_api_key: str = Field(default="", alias="OPENAI_COMPAT_API_KEY")
    openai_compat_model: str = Field(default="guardflow-simulated-llm", alias="OPENAI_COMPAT_MODEL")
    enable_llm_review: bool = Field(default=False, alias="ENABLE_LLM_REVIEW")
    max_request_bytes: int = Field(default=1_048_576, alias="GUARDFLOW_MAX_REQUEST_BYTES")
    max_text_chars: int = Field(default=200_000, alias="GUARDFLOW_MAX_TEXT_CHARS")
    max_upload_bytes: int = Field(default=5_242_880, alias="GUARDFLOW_MAX_UPLOAD_BYTES")
    audit_persist_raw: bool = Field(default=False, alias="GUARDFLOW_AUDIT_PERSIST_RAW")
    audit_export_limit: int = Field(default=1_000, alias="GUARDFLOW_AUDIT_EXPORT_LIMIT")
    audit_retention_days: int = Field(default=30, alias="GUARDFLOW_AUDIT_RETENTION_DAYS")
    safe_egress_domains_raw: str = Field(default="example.invalid,localhost,127.0.0.1", alias="GUARDFLOW_SAFE_EGRESS_DOMAINS")
    default_workspace_id: str = Field(default="default", alias="GUARDFLOW_DEFAULT_WORKSPACE_ID")

    @cached_property
    def cors_origins(self) -> list[str]:
        return [item.strip() for item in self.cors_origins_raw.split(",") if item.strip()]

    @cached_property
    def trusted_hosts(self) -> list[str]:
        return [item.strip() for item in self.trusted_hosts_raw.split(",") if item.strip()]

    @cached_property
    def safe_egress_domains(self) -> list[str]:
        return [item.strip().lower() for item in self.safe_egress_domains_raw.split(",") if item.strip()]


settings = Settings()
