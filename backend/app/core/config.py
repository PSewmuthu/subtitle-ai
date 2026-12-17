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
