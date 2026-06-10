from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    # Telegram
    telegram_bot_token: str = Field(..., env="TELEGRAM_BOT_TOKEN")

    # Groq (free AI API)
    groq_api_key: str = Field("", env="GROQ_API_KEY")

    # Finnhub
    finnhub_api_key: str = Field("", env="FINNHUB_API_KEY")

    # NewsAPI
    newsapi_key: str = Field("", env="NEWSAPI_KEY")

    # Database
    database_url: str = Field("sqlite:///./stock_bot.db", env="DATABASE_URL")

    # App
    log_level: str = Field("INFO", env="LOG_LEVEL")
    cache_ttl_minutes: int = Field(30, env="CACHE_TTL_MINUTES")
    max_requests_per_hour: int = Field(10, env="MAX_REQUESTS_PER_HOUR")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()