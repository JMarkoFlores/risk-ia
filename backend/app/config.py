"""Application configuration module using Pydantic Settings."""
import os
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    # App General
    APP_NAME: str = "RiskIA"
    ENVIRONMENT: str = "production"
    DEBUG: bool = False
    VERSION: str = "1.0.0"

    # Security & Auth
    SECRET_KEY: str = "riskia_super_secure_secret_key_change_in_production_9823471092384712093847"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480
    ARGON2_TIME_COST: int = 2
    ARGON2_MEMORY_COST: int = 65536
    ARGON2_PARALLELISM: int = 2

    # Database
    POSTGRES_USER: str = "riskia_admin"
    POSTGRES_PASSWORD: str = "riskia_secure_password_2026"
    POSTGRES_DB: str = "riskia_db"
    POSTGRES_HOST: str = "postgres"
    POSTGRES_PORT: int = 5432
    DATABASE_URL: str = "postgresql+psycopg2://riskia_admin:riskia_secure_password_2026@postgres:5432/riskia_db"

    # Redis
    REDIS_HOST: str = "redis"
    REDIS_PORT: int = 6379
    REDIS_URL: str = "redis://redis:6379/0"

    # LangFlow
    LANGFLOW_BASE_URL: str = "http://langflow:7860"
    LANGFLOW_API_KEY: str = ""

    # n8n
    N8N_BASE_URL: str = "http://n8n:5678"
    N8N_WEBHOOK_URL: str = "http://n8n:5678/webhook"
    N8N_WEBHOOK_SECRET: str = "riskia_n8n_secret_token_123"

    # AI Model Settings
    DEFAULT_AI_PROVIDER: str = "mock"  # mock, openai, groq, ollama
    AI_MODEL_NAME: str = "gpt-4o"
    OPENAI_API_KEY: str = ""
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "openai/gpt-oss-120b"
    OLLAMA_BASE_URL: str = "http://host.docker.internal:11434"

    # CORS
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:80,http://frontend:3000,http://127.0.0.1:3000"

    # Scientific Charts
    CHART_DEFAULT_DPI: int = 600

    # Uploads & Storage
    UPLOAD_DIR: str = "/app/uploads"
    EXPORTS_DIR: str = "/app/exports"

    # Motor ML/DL (.h5 exportado por Flask + Streamlit)
    MODELS_DIR: str = "/app/models"
    H5_MODEL_PATH: str = "/app/models/riskia_model.h5"
    H5_PREPROCESSOR_PATH: str = "/app/models/riskia_preprocessor.json"
    H5_METADATA_PATH: str = "/app/models/riskia_model_metadata.json"
    MOTOR_API_URL: str = "http://motor-flask:5000"

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()

# Ensure local directories exist
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
os.makedirs(settings.EXPORTS_DIR, exist_ok=True)
