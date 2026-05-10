from abc import ABC, abstractmethod
from typing import Any, TypeVar
from uuid import NAMESPACE_URL, uuid5

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings

from src._config.config import Settings


TVectorStoreProvider = TypeVar("TVectorStoreProvider", bound="VectorStoreProvider")
_VECTOR_DB_PROVIDER_REGISTRY: dict[str, type["VectorStoreProvider"]] = {}


def vector_db_provider(*names: str):
    """Class decorator used to register vector database providers by aliases."""

    def decorator(cls: type[TVectorStoreProvider]) -> type[TVectorStoreProvider]:
        for name in names:
            normalized = name.lower().strip()
            if not normalized:
                continue
            _VECTOR_DB_PROVIDER_REGISTRY[normalized] = cls
        return cls

    return decorator


class VectorStoreProvider(ABC):
    @abstractmethod
    def build(
        self,
        settings: Settings,
        embeddings: Embeddings,
        collection_name: str,
    ) -> Any:
        raise NotImplementedError


@vector_db_provider("chroma")
class ChromaVectorStoreProvider(VectorStoreProvider):
    def build(
        self,
        settings: Settings,
        embeddings: Embeddings,
        collection_name: str,
    ) -> Any:
        from langchain_chroma import Chroma

        return Chroma(
            collection_name=collection_name,
            embedding_function=embeddings,
            host=settings.chroma_host,
            port=settings.chroma_port,
            ssl=settings.chroma_ssl,
        )


@vector_db_provider("qdrant")
class QdrantVectorStoreProvider(VectorStoreProvider):
    def _get_dimension(self, settings: Settings, embeddings: Embeddings) -> int:
        """
        Returns the embedding dimension. Uses a lookup table for common models
        to avoid a 'probe' API call to the provider.
        """
        # Common model dimension lookup
        dimensions = {
            "text-embedding-3-small": 1536,
            "text-embedding-3-large": 3072,
            "text-embedding-ada-002": 1536,
            "nomic-embed-text": 768,
        }
        
        model_name = settings.embedding_model
        if model_name in dimensions:
            return dimensions[model_name]
            
        # Fallback: probe the provider
        return len(embeddings.embed_query("dimension_probe"))

    def build(
        self,
        settings: Settings,
        embeddings: Embeddings,
        collection_name: str,
    ) -> Any:
        from langchain_qdrant import QdrantVectorStore
        from qdrant_client import QdrantClient
        from qdrant_client.http.models import Distance, VectorParams

        client = QdrantClient(
            url=settings.qdrant_url,
            api_key=settings.qdrant_api_key,
            prefer_grpc=settings.qdrant_prefer_grpc,
        )

        try:
            client.get_collection(collection_name)
        except Exception:
            # Create collection lazily.
            vector_size = self._get_dimension(settings, embeddings)
            client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
            )

        return QdrantVectorStore(
            client=client,
            collection_name=collection_name,
            embedding=embeddings,
        )


def get_vector_db_provider(name: str) -> VectorStoreProvider:
    normalized = name.lower().strip()
    provider_cls = _VECTOR_DB_PROVIDER_REGISTRY.get(normalized)
    if provider_cls:
        return provider_cls()
    raise ValueError(f"Unsupported vector DB provider: {name}")


def list_vector_db_providers() -> list[str]:
    return sorted(_VECTOR_DB_PROVIDER_REGISTRY.keys())


def get_vector_store(
    settings: Settings,
    embeddings: Embeddings,
    collection_name: str,
) -> Any:
    provider = get_vector_db_provider(settings.vector_db_provider)
    return provider.build(
        settings=settings,
        embeddings=embeddings,
        collection_name=collection_name,
    )


def upsert_documents(vector_store: Any, documents: list[Document]) -> int:
    if not documents:
        return 0

    # Qdrant requires point IDs to be UUID or integer. Use deterministic UUIDs
    # derived from chunk_id so repeated ingests remain idempotent.
    ids = [str(uuid5(NAMESPACE_URL, str(doc.metadata["chunk_id"]))) for doc in documents]
    vector_store.add_documents(documents=documents, ids=ids)
    return len(ids)
