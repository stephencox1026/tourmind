"""Configuration loaded from environment / .env."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

load_dotenv()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="TOURMIND_",
        env_file=".env",
        extra="ignore",
        populate_by_name=True,
    )

    openai_api_key: str | None = Field(default=None, validation_alias="OPENAI_API_KEY")
    llm_provider: str = "ollama"
    chat_model: str = "qwen2.5:7b"
    planner_model: str = "qwen2.5:7b"
    analyst_model: str = "qwen2.5:7b"
    ollama_base_url: str = "http://127.0.0.1:11434"
    offline: bool = False

    graph_variant: str = "v1"
    ab_split: float = 0.9

    database_url: str | None = None
    redis_url: str = "redis://localhost:6379/0"

    data_dir: Path = Path("data")
    cache_dir: Path = Path("data/cache")
    docs_dir: Path = Path("data/docs")
    index_dir: Path = Path("data/index")
    db_path: Path = Path("data/warehouse.db")
    models_dir: Path = Path("data/models")

    top_k: int = 5
    chunk_size: int = 800
    chunk_overlap: int = 120

    api_port: int = 8504
    ui_port: int = 8505
    api_url: str | None = None

    trace_provider: str = "none"
    jaeger_endpoint: str = "http://localhost:4318"

    setlistfm_api_key: str | None = Field(default=None, validation_alias="SETLISTFM_API_KEY")

    @property
    def uses_ollama(self) -> bool:
        return self.llm_provider.strip().lower() == "ollama"

    @property
    def is_offline(self) -> bool:
        provider = self.llm_provider.strip().lower()
        if self.offline or provider == "offline":
            return True
        if provider == "ollama":
            return False
        return not (self.openai_api_key or "").strip()

    @property
    def uses_postgres(self) -> bool:
        return bool(self.database_url)

    def ensure_dirs(self) -> None:
        for d in (self.data_dir, self.cache_dir, self.docs_dir, self.index_dir, self.models_dir):
            d.mkdir(parents=True, exist_ok=True)
        if not self.uses_postgres:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    return Settings()
