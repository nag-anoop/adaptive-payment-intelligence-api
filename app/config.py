from pathlib import Path
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / "../.env",
        case_sensitive=False,
    )

    app_env: str = Field(default="local", validation_alias="APP_ENV")
    database_url: str = Field(default="postgresql+psycopg://apix_user:apix_password@postgres:5432/apix_db", validation_alias="DATABASE_URL")
    redis_url: str = Field(default="redis://redis:6379/0", validation_alias="REDIS_URL")
    default_partner_id: str = Field(default="BANK_001", validation_alias="DEFAULT_PARTNER_ID")
    default_api_key: SecretStr = Field(default="demo-api-key-1234", validation_alias="DEFAULT_API_KEY")
    api_key_salt: SecretStr = Field(default="apix-demo-salt", validation_alias="API_KEY_SALT")
    enable_llm: bool = Field(default=False, validation_alias="ENABLE_LLM")
    enable_vector_search: bool = Field(default=False, validation_alias="ENABLE_VECTOR_SEARCH")
    enable_langgraph_copilot: bool = Field(default=False, validation_alias="ENABLE_LANGGRAPH_COPILOT")
    enable_policy_rag: bool = Field(default=False, validation_alias="ENABLE_POLICY_RAG")
    enable_historical_decision_search: bool = Field(default=False, validation_alias="ENABLE_HISTORICAL_DECISION_SEARCH")
    cors_allow_origins: str = Field(default="http://localhost:8501,http://localhost:3000,http://localhost:8080,http://localhost:8081", validation_alias="CORS_ALLOW_ORIGINS")
    max_request_bytes: int = Field(default=1_000_000, validation_alias="MAX_REQUEST_BYTES")
    default_rate_limit_per_minute: int = Field(default=120, validation_alias="DEFAULT_RATE_LIMIT_PER_MINUTE")
    metrics_scrape_token: SecretStr = Field(default="apix-local-metrics-token", validation_alias="METRICS_SCRAPE_TOKEN")
    allow_metadata_create_all: bool = Field(default=True, validation_alias="ALLOW_METADATA_CREATE_ALL")
    docs_chat_provider: str = Field(default="local", validation_alias="DOCS_CHAT_PROVIDER")
    docs_chat_model: str = Field(default="", validation_alias="DOCS_CHAT_MODEL")
    docs_chat_temperature: float = Field(default=0.2, validation_alias="DOCS_CHAT_TEMPERATURE")
    openai_api_key: SecretStr | None = Field(default=None, validation_alias="OPENAI_API_KEY")
    openai_base_url: str = Field(default="https://api.openai.com/v1", validation_alias="OPENAI_BASE_URL")
    groq_api_key: SecretStr | None = Field(default=None, validation_alias="GROQ_API_KEY")
    groq_base_url: str = Field(default="https://api.groq.com/openai/v1", validation_alias="GROQ_BASE_URL")
    gemini_api_key: SecretStr | None = Field(default=None, validation_alias="GEMINI_API_KEY")
    gemini_base_url: str = Field(default="https://generativelanguage.googleapis.com/v1beta", validation_alias="GEMINI_BASE_URL")
    ollama_base_url: str = Field(default="http://localhost:11434", validation_alias="OLLAMA_BASE_URL")


settings = Settings()
