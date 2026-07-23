"""
Application configuration using Pydantic Settings.

Settings are loaded from environment variables (and a local .env file when
present). A single `Settings` class is environment-aware via the
`ENVIRONMENT` variable (development | testing | production) so behavior
(debug flags, docs exposure, log level) can differ per environment without
branching application code.
"""
from functools import lru_cache
from typing import List, Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central application settings, sourced from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # --- Core -----------------------------------------------------------
    APP_NAME: str = "SentinelAI"
    APP_VERSION: str = "0.1.0"
    ENVIRONMENT: Literal["development", "testing", "production"] = "development"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"

    # --- Security ---------------------------------------------------------
    SECRET_KEY: str = Field(
        default="CHANGE_ME_DEV_ONLY_SECRET_KEY",
        description="Symmetric key used to sign JWT access/refresh tokens.",
    )
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # --- CORS ---------------------------------------------------------------
    CORS_ORIGINS: List[str] = ["http://localhost:5173", "http://localhost:3000"]

    # --- Database -------------------------------------------------------
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str = "sentinelai"
    POSTGRES_PASSWORD: str = "sentinelai"
    POSTGRES_DB: str = "sentinelai"
    DATABASE_ECHO: bool = False

    # --- OpenSearch ---
    OPENSEARCH_HOST: str = "localhost"
    OPENSEARCH_PORT: int = 9200
    OPENSEARCH_SCHEME: str = "http"
    OPENSEARCH_USE_SSL: bool = False
    OPENSEARCH_VERIFY_CERTS: bool = False
    OPENSEARCH_USERNAME: str = ""
    OPENSEARCH_PASSWORD: str = ""
    OPENSEARCH_INDEX_PREFIX: str = "sentinelai"
    OPENSEARCH_REQUEST_TIMEOUT: int = 10

    # --- ChromaDB (referenced now, wired up in a later sprint) ----------
    CHROMADB_HOST: str = "localhost"
    CHROMADB_PORT: int = 8001
    CHROMADB_COLLECTION_PREFIX: str = "sentinelai"
    CHROMADB_EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"

    # --- Knowledge base source data (Sprint 4) ---
    KNOWLEDGE_BASE_DIR: str = "knowledge_base"

    # --- Ollama (referenced now, wired up in a later sprint) ------------
    OLLAMA_HOST: str = "localhost"
    OLLAMA_PORT: int = 11434
    OLLAMA_MODEL: str = "llama3.2:3b"

    # --- Logging ---------------------------------------------------------
    LOG_LEVEL: str = "INFO"
    LOG_DIR: str = "logs"

    # --- Log upload validation ---
    MAX_UPLOAD_FILE_SIZE_MB: int = 50
    ALLOWED_UPLOAD_EXTENSIONS: list[str] = ["csv", "json", "ndjson", "log"]

    # --- Sigma detection rules ---
    SIGMA_RULES_DIR: str = "detection_rules/sigma"

    # --- Anomaly detection (Isolation Forest) ---
    ANOMALY_MODEL_PATH: str = "detection_models/isolation_forest.joblib"
    ANOMALY_CONTAMINATION: float = 0.05
    ANOMALY_MIN_TRAINING_SAMPLES: int = 20
    ANOMALY_N_ESTIMATORS: int = 100
    ANOMALY_RANDOM_STATE: int = 42

    # --- Risk scoring ---
    ASSET_IMPORTANCE_CONFIG_PATH: str = "detection_rules/asset_importance.yml"
    RISK_FREQUENCY_WINDOW_MINUTES: int = 60
    MOCK_ADMIN_USERNAME: str = "admin"
    MOCK_ADMIN_PASSWORD: str = "changeme"
    MOCK_ADMIN_ROLE: str = "admin"

    @field_validator("ENVIRONMENT")
    @classmethod
    def _normalize_environment(cls, value: str) -> str:
        return value.lower()

    @property
    def SQLALCHEMY_DATABASE_URI(self) -> str:
        return (
            f"postgresql+psycopg2://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"

    @property
    def is_testing(self) -> bool:
        return self.ENVIRONMENT == "testing"


class DevelopmentSettings(Settings):
    DEBUG: bool = True
    DATABASE_ECHO: bool = True


class TestingSettings(Settings):
    ENVIRONMENT: Literal["development", "testing", "production"] = "testing"
    DEBUG: bool = True

    @property
    def SQLALCHEMY_DATABASE_URI(self) -> str:
        """
        Deliberately overrides the base property rather than relying on a
        different POSTGRES_DB class default — a class-level default field
        can be silently overridden by an explicit POSTGRES_DB value in
        .env (env_file values take precedence over field defaults in
        Pydantic Settings), which previously caused test runs to target
        the real development database instead of an isolated test one.
        This property forces a "_test" suffix unconditionally, so test
        isolation can never accidentally depend on .env not defining
        POSTGRES_DB.
        """
        return (
            f"postgresql+psycopg2://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}_test"
        )


class ProductionSettings(Settings):
    DEBUG: bool = False
    DATABASE_ECHO: bool = False


@lru_cache
def get_settings() -> Settings:
    """
    Return a cached Settings instance, selecting the environment-specific
    subclass based on the ENVIRONMENT variable. Cached via lru_cache so the
    .env file is parsed only once per process.
    """
    import os

    env = os.getenv("ENVIRONMENT", "development").lower()
    settings_map = {
        "development": DevelopmentSettings,
        "testing": TestingSettings,
        "production": ProductionSettings,
    }
    settings_cls = settings_map.get(env, DevelopmentSettings)
    return settings_cls()