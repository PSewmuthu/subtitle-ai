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
    llm_provider: str | None = None
    llm_api_key: str | None = None
    llm_model_name: str | None = None
    llm_base_url: str | None = None
    llm_fallback_model_name: str | None = None

    llm_batch_size: int = 25
    llm_batch_max_chars: int = 2800  # soft cap on source characters per request
    llm_context_cues: int = 6
    llm_max_output_tokens: int = 8192
    llm_retry_attempts: int = 4
    llm_fallback_retry_attempts: int = 2
    llm_retry_initial_delay: float = 2.0
    llm_retry_max_delay: float = 30.0
    llm_request_timeout: float = 120.0

    # Speed: how many requests may be in flight, and the provider's rate limit.
    llm_concurrency: int = 4
    llm_requests_per_minute: int = 18

    # Optional model behaviour switches.
    llm_json_mode: bool = True # send response_format=json_object
    llm_temperature: float = 0.2
    llm_reasoning_effort: str | None = None  # OpenRouter only: "low" | "medium" | "high" | "none"

    # Quality: extra model calls that improve consistency / catch mistakes.
    llm_bible_max_chars: int = 24000 # how much of the script the "story bible" call may read
    llm_repair_rounds: int = 2 # re-ask only for missing / untranslated cues

    app_name: str = "Subtitle AI"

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
