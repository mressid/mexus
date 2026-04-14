from langchain_core.embeddings import Embeddings

from src.config import Settings
from src.rag.providers import get_embedding_provider


def get_embeddings(settings: Settings) -> Embeddings:
    provider = get_embedding_provider(settings.embedding_provider)
    return provider.build(settings)
