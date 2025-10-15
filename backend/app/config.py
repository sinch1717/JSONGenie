"""
Configuration management for JSONGenie Backend
Loads environment variables and provides application settings.
"""

from pydantic_settings import BaseSettings
from typing import List
from functools import lru_cache
import os


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    """
    
    # Application settings
    APP_NAME: str = "JSONGenie"
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    
    # CORS settings
    ALLOWED_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
    ]
    
    # LLM Provider settings
    LLM_PROVIDER: str = "gemini"  # gemini, openai, anthropic
    GEMINI_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""
    
    # LLM Model settings
    GEMINI_MODEL: str = "gemini-pro"
    OPENAI_MODEL: str = "gpt-4"
    ANTHROPIC_MODEL: str = "claude-3-sonnet-20240229"
    
    # LLM behavior settings
    LLM_TEMPERATURE: float = 0.0  # Deterministic outputs
    LLM_MAX_RETRIES: int = 2
    LLM_TIMEOUT: int = 30  # seconds
    
    # JOLT Executor settings
    MAX_JSON_SIZE: int = 1048576  # 1MB max JSON size
    MAX_SPEC_OPERATIONS: int = 100  # Max operations in a JOLT spec
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """
    Get cached settings instance.
    Uses LRU cache to avoid reloading environment variables on every call.
    
    Returns:
        Settings: Application settings
    """
    return Settings()


# Global settings instance
settings = get_settings()