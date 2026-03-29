"""
OpsLens AI — central config via environment variables.
Copy .env.example to .env and fill in your Groq key.
"""
import os
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    max_file_mb: int = 200
    session_ttl_seconds: int = 900


settings = Settings()
