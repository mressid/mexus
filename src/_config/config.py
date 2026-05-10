from functools import lru_cache

from dotenv import load_dotenv
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

load_dotenv()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "B2B Scraping RAG API"
    app_env: str = "dev"

    embedding_provider: str = Field(default="openai")
    embedding_model: str = Field(default="text-embedding-3-small")
    embedding_api_key: str | None = None
    embedding_base_url: str | None = None
    openrouter_api_key: str | None = None
    openrouter_base_url: str = "https://openrouter.ai/api/v1"

    llm_provider: str = Field(default="openai")
    llm_model: str = Field(default="gpt-4o-mini")
    llm_api_key: str | None = None
    llm_base_url: str | None = None

    # Google Model Paramters
    google_gemini_api_key: str
    google_gemini_model_name: str

    vector_db_provider: str = Field(default="qdrant")

    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: str | None = None
    qdrant_prefer_grpc: bool = False

    chroma_host: str = "localhost"
    chroma_port: int = 8001
    chroma_ssl: bool = False
    default_collection: str = "default"

    # MongoDB for job store
    mongo_uri: str = "mongodb://localhost:27017"
    mongo_db_name: str = "b2b_rag"

    request_timeout_seconds: float = 15.0
    crawl_delay_seconds: float = 0.2
    user_agent: str = "B2B-RAG-Bot/1.0"
    default_top_k: int = 4
    
    # Logging Configuration
    log_level: str = Field(default="INFO")
    log_format: str = Field(
        default="%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    )

    def chroma_base_url(self) -> str:
        scheme = "https" if self.chroma_ssl else "http"
        return f"{scheme}://{self.chroma_host}:{self.chroma_port}"

    def vector_db_base_url(self) -> str:
        provider = self.vector_db_provider.lower().strip()
        if provider == "qdrant":
            return self.qdrant_url
        if provider == "chroma":
            return self.chroma_base_url()
        return "unknown"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
