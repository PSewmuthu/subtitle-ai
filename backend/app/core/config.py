from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # CORS Settings
    cors_origins: str = "*"
    cors_credentials: bool = True
    cors_methods: str = "*"
    cors_headers: str = "*"

    # Subtitle Settings
    max_upload_size_mb: int = 20
    max_cues: int = 12000

    # LLM API Settings
    llm_provider: str = ""
    llm_api_key: str = ""
    llm_model_name: str = ""
    llm_fallback_model_name: str = ""

    llm_batch_size: int = 8
    llm_context_cues: int = 5
    llm_max_output_tokens: int = 8192
    llm_retry_attempts: int = 4
    llm_fallback_retry_attempts: int = 2
    llm_retry_initial_delay: float = 2.0
    llm_retry_max_delay: float = 30.0
    llm_batch_delay: float = 2.0
    llm_request_timeout: float = 120.0

    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_site_url: str = "http://localhost:5173"
    openrouter_app_name: str = "Subtitle AI"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def allow_origins(self) -> list[str]:
        return [x.strip() for x in self.cors_origins.split(",") if x.strip()]

    @property
    def allow_methods(self) -> list[str]:
        return [x.strip() for x in self.cors_methods.split(",") if x.strip()]

    @property
    def allow_headers(self) -> list[str]:
        return [x.strip() for x in self.cors_headers.split(",") if x.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
