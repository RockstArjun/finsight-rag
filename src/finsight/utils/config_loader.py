"""Loads and merges configs/app.yaml, configs/models.yaml, and .env into one settings object."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    ollama_base_url: str = "http://localhost:11434"
    generation_model: str = "llama3.1:8b"
    embedding_model: str = "nomic-embed-text"
    qdrant_url: str = "http://localhost:6333"
    qdrant_collection: str = "finsight_filings"
    tavily_api_key: str = ""
    max_self_correction_retries: int = 2

    class Config:
        env_file = ".env"
