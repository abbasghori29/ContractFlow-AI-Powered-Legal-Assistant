"""
Application configuration
"""

import os
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings"""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True,
        extra="ignore",  # Ignore extra fields in .env file
    )
    
    # API Settings
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "Contract Analysis API"
    VERSION: str = "1.0.0"
    
    # Database Settings
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "postgresql://postgres:postgres@localhost:5432/contract-bot"
    )
    
    # Google Gemini Settings
    GOOGLE_API_KEY: Optional[str] = os.getenv("GOOGLE_API_KEY")
    GEMINI_MODEL: str = "gemini-2.5-pro"
    GEMINI_TEMPERATURE: float = 0
    GEMINI_MAX_RETRIES: int = 2
    
    # Security Settings
    SECRET_KEY: str = os.getenv("SECRET_KEY", "your-secret-key-change-in-production")
    
    # CORS Settings
    CORS_ORIGINS: list[str] = ["*"]
    
    # Optional: Other API keys that might be in .env but not used by this app
    PINECONE_API_KEY: Optional[str] = None
    OPENROUTER_API_KEY: Optional[str] = None


settings = Settings()

