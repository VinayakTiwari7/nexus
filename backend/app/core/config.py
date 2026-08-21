from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional


class Settings(BaseSettings):
    PROJECT_NAME: str = "Nexus — Agentic RAG Assistant"
    VERSION: str = "0.1.0"
    API_V1_STR: str = "/api"

    # Server setup
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Gemini LLM settings
    GEMINI_API_KEY: Optional[str] = None
    GEMINI_MODEL: str = "gemini-1.5-flash"

    # Embedding & Retrieval settings
    EMBEDDING_MODEL: str = "models/text-embedding-004"
    EMBEDDING_DIMENSION: int = 768
    EMBEDDING_MODE: str = "auto"  # "auto", "gemini", or "offline"
    DEFAULT_RETRIEVAL_TOP_K: int = 4

    # Chroma DB Settings
    CHROMA_PERSIST_DIRECTORY: str = "./data/chroma_db"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()

