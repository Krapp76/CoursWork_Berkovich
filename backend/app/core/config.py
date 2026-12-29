from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: str = (
        "postgresql+psycopg://reviews_user:change_me@localhost:5432/scientific_reviews"
    )
    redis_url: str = "redis://localhost:6379/0"
    secret_key: str = "development-only-change-me"
    access_token_expire_minutes: int = 60
    openalex_api_key: str = ""
    collection_enabled: bool = False
    collection_batch: int = Field(default=20, ge=1, le=100)
    collection_interval_minutes: Literal[5, 10, 15, 20, 30, 60] = 15
    analytics_cache_ttl: int = Field(default=60, ge=1, le=3600)
    sentiment_provider: Literal["lexicon", "context_lexicon", "tfidf", "transformers"] = "context_lexicon"
    sentiment_model: str = "nlptown/bert-base-multilingual-uncased-sentiment"
    reddit_client_id: str = ""
    reddit_client_secret: str = ""
    reddit_user_agent: str = "scientific-reviews-coursework/1.0"
    cors_origins: str = "http://localhost:5173"


settings = Settings()
