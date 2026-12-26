"""Application settings, read from environment variables and `.env`."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
REPO_DIR = BACKEND_DIR.parent

DEV_JWT_SECRET = "development-only-secret-change-before-deploying"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(REPO_DIR / ".env", BACKEND_DIR / ".env"),
        env_ignore_empty=True,
        extra="ignore",
    )

    app_env: Literal["development", "production"] = "development"
    log_level: str = "INFO"
    log_format: Literal["text", "json"] = "text"
    cors_origins: list[str] = []

    # Data
    database_url: str = "postgresql://postgres:password@localhost:5432/claims_db"
    data_dir: Path = REPO_DIR / "data"
    seed_demo_data: bool = False
    demo_user_password: SecretStr | None = None

    # Auth
    jwt_secret: SecretStr = SecretStr(DEV_JWT_SECRET)
    access_token_minutes: int = Field(default=480, ge=5)

    # AI. "offline" uses deterministic rules and needs no API key.
    llm_provider: Literal["offline", "gemini"] = "offline"
    gemini_api_key: SecretStr | None = None
    gemini_model: str = "gemini-3.8-flash"
    llm_timeout_seconds: int = 60
    # Photographs cannot be masked like text, so sending them is a separate choice.
    read_photos: bool = False
    llm_input_cost_per_million: float = 0.0
    llm_output_cost_per_million: float = 0.0

    embedding_provider: Literal["offline", "gemini"] | None = None
    gemini_embedding_model: str = "gemini-embedding-2"
    # Fixed when the table is created. Changing it means recreating claim_chunks.
    embedding_dimensions: int = Field(default=768, ge=128, le=2000)

    # Retrieval
    reranker: Literal["structured", "llm"] = "structured"
    retrieval_candidates: int = Field(default=20, ge=1)
    max_matches: int = Field(default=4, ge=1, le=10)
    relevance_strong: float = Field(default=0.65, ge=0, le=1)
    relevance_weak: float = Field(default=0.45, ge=0, le=1)

    # Document storage
    storage_backend: Literal["local", "s3"] = "local"
    evidence_dir: Path | None = None  # The evidence folder in data_dir when not set.
    s3_bucket: str | None = None
    s3_endpoint_url: str | None = None
    s3_region: str | None = None
    s3_access_key_id: SecretStr | None = None
    s3_secret_access_key: SecretStr | None = None
    max_upload_mb: int = Field(default=10, ge=1)
    # A ClamAV server that checks uploads for malware. Off until this is set.
    clamav_host: str | None = None
    clamav_port: int = 3310

    # Observability. Both stay off until these are set.
    otel_exporter_otlp_endpoint: str | None = None
    langfuse_public_key: str | None = None
    langfuse_secret_key: SecretStr | None = None
    langfuse_base_url: str | None = None

    @model_validator(mode="after")
    def check_consistency(self) -> "Settings":
        if self.evidence_dir is None:
            self.evidence_dir = self.data_dir / "evidence"
        if self.embedding_provider is None:
            self.embedding_provider = self.llm_provider
        if "gemini" in (self.llm_provider, self.embedding_provider) and not self.gemini_api_key:
            raise ValueError(
                "GEMINI_API_KEY is required when LLM_PROVIDER or EMBEDDING_PROVIDER is 'gemini'. "
                "Set the key, or use 'offline'."
            )
        if self.reranker == "llm" and self.llm_provider == "offline":
            raise ValueError("RERANKER=llm needs LLM_PROVIDER=gemini.")
        if self.read_photos and self.llm_provider == "offline":
            raise ValueError("READ_PHOTOS=true needs LLM_PROVIDER=gemini.")
        if self.storage_backend == "s3" and not self.s3_bucket:
            raise ValueError("S3_BUCKET is required when STORAGE_BACKEND is 's3'.")
        if self.relevance_weak >= self.relevance_strong:
            raise ValueError("RELEVANCE_WEAK must be lower than RELEVANCE_STRONG.")
        if self.app_env == "production":
            secret = self.jwt_secret.get_secret_value()
            if secret == DEV_JWT_SECRET or len(secret) < 32:
                raise ValueError("Set JWT_SECRET to at least 32 random characters in production.")
            if self.seed_demo_data:
                raise ValueError("SEED_DEMO_DATA must be off in production.")
        return self

    @property
    def sqlalchemy_url(self) -> str:
        """The database URL with the psycopg 3 driver named explicitly."""
        for prefix in ("postgresql://", "postgres://"):
            if self.database_url.startswith(prefix):
                return "postgresql+psycopg://" + self.database_url.removeprefix(prefix)
        return self.database_url


@lru_cache
def get_settings() -> Settings:
    return Settings()
