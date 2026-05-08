from langchain_core.embeddings import Embeddings

from src._config.config import Settings
from src.atoms.rag.providers import get_embedding_provider


def get_embeddings(settings: Settings) -> Embeddings:
    provider = get_embedding_provider(settings.embedding_provider)
    return provider.build(settings)
