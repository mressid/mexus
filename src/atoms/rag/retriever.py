from langchain_core.documents import Document

from src._config.config import Settings
from src.atoms.rag.embeddings import get_embeddings
from src.atoms.rag.vector_store import get_vector_store


def retrieve_documents(
    question: str,
    settings: Settings,
    collection_name: str,
    top_k: int,
) -> list[Document]:
    embeddings = get_embeddings(settings)
    vector_store = get_vector_store(
        settings=settings,
        embeddings=embeddings,
        collection_name=collection_name,
    )
    return vector_store.similarity_search(question, k=top_k)
