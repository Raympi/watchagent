from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "sqlite:///./data/watchagent.db"
    poll_interval_seconds: int = 300
    enable_background_poller: bool = True

    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()