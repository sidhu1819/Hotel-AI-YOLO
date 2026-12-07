from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings, loaded from environment variables / .env."""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    app_name: str = "Smart Hotel Management System"
    api_v1_prefix: str = "/api/v1"

    database_url: str = "postgresql+psycopg://hotel:hotel@localhost:5432/hotel_ai"

    secret_key: str = "dev-secret-change-me"
    access_token_expire_minutes: int = 720

    # Shared key used by the YOLO detector service when posting detections.
    detector_api_key: str = "dev-detector-key"

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Demo data created on first start.
    seed_admin_email: str = "admin@hotel.ai"
    seed_admin_password: str = "admin123"
    seed_staff_email: str = "staff@hotel.ai"
    seed_staff_password: str = "staff123"
    seed_tables: int = 8

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
