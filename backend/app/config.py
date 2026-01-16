"""
Institutional Trading Desk - Configuration Settings

Centralized configuration using Pydantic Settings for type-safe,
environment-based configuration management.
"""

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class LLMSettings(BaseSettings):
    """LLM provider configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # API Keys
    groq_api_key: SecretStr = Field(default=SecretStr(""))

    fallback_model: str = Field(default="llama-3.3-70b-versatile")
    embedding_model: str = Field(default="BAAI/bge-small-en-v1.5")

    # Timeouts
    llm_timeout: int = Field(default=60, ge=10, le=300)


class PineconeSettings(BaseSettings):
    """Pinecone vector database configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="PINECONE_",
        extra="ignore",
    )

    api_key: SecretStr = Field(default=SecretStr(""))
    environment: str = Field(default="us-east-1")
    index_name: str = Field(default="trading-desk-index")


class RAGSettings(BaseSettings):
    """RAG pipeline configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Chunking
    chunk_size: int = Field(default=1500, ge=100, le=8000)
    chunk_overlap: int = Field(default=200, ge=0, le=1000)

    # Retrieval
    top_k_results: int = Field(default=10, ge=1, le=50)
    rerank_top_k: int = Field(default=5, ge=1, le=20)
    min_relevance_score: float = Field(default=0.7, ge=0.0, le=1.0)

    # Timeouts
    retrieval_timeout: int = Field(default=30, ge=5, le=120)


class ReliabilitySettings(BaseSettings):
    """Retry and reliability configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    max_retries: int = Field(default=3, ge=1, le=10)
    retry_delay_seconds: float = Field(default=1.0, ge=0.1, le=30.0)
    retry_exponential_base: float = Field(default=2.0, ge=1.0, le=5.0)

    # Thresholds
    min_confidence_threshold: float = Field(default=0.6, ge=0.0, le=1.0)
    high_risk_threshold: float = Field(default=0.8, ge=0.0, le=1.0)

    # Timeouts
    agent_timeout: int = Field(default=120, ge=30, le=600)


class CheckpointSettings(BaseSettings):
    """Checkpointing and persistence configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    checkpoint_storage: Literal["memory", "sqlite", "postgres"] = Field(default="memory")
    sqlite_checkpoint_path: str = Field(default="./data/checkpoints.db")
    postgres_connection_string: str | None = Field(default=None)


class Settings(BaseSettings):
    """Main application settings aggregating all sub-configurations."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Server
    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8000, ge=1, le=65535)
    debug: bool = Field(default=False)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = Field(default="INFO")

    # CORS
    cors_origins: str = Field(default="http://localhost:3000,http://localhost:8000")

    # Sub-configurations (loaded from same .env)
    llm: LLMSettings = Field(default_factory=LLMSettings)
    pinecone: PineconeSettings = Field(default_factory=PineconeSettings)
    rag: RAGSettings = Field(default_factory=RAGSettings)
    reliability: ReliabilitySettings = Field(default_factory=ReliabilitySettings)
    checkpoint: CheckpointSettings = Field(default_factory=CheckpointSettings)

    @property
    def cors_origins_list(self) -> list[str]:
        """Parse CORS origins into a list."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    def has_groq_key(self) -> bool:
        """Check if Groq API key is configured."""
        return bool(self.llm.groq_api_key.get_secret_value())

    def has_pinecone_key(self) -> bool:
        """Check if Pinecone API key is configured."""
        return bool(self.pinecone.api_key.get_secret_value())


@lru_cache
def get_settings() -> Settings:
    """
    Get cached settings instance.
    
    Uses lru_cache to ensure settings are only loaded once per process,
    improving performance and ensuring consistency.
    """
    return Settings()

