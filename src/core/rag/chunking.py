from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from src.core.ingestion.normalize import make_chunk_id


def split_documents(
    documents: list[Document],
    chunk_size: int = 900,
    chunk_overlap: int = 150,
) -> list[Document]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )

    chunked_docs = splitter.split_documents(documents)
    enriched_chunks: list[Document] = []

    for index, chunk in enumerate(chunked_docs):
        doc_id = chunk.metadata.get("document_id", "")
        chunk_id = make_chunk_id(doc_id, index, chunk.page_content)
        metadata = {
            **chunk.metadata,
            "chunk_id": chunk_id,
            "chunk_index": index,
            "site_url": chunk.metadata.get("url", ""),
        }
        enriched_chunks.append(Document(page_content=chunk.page_content, metadata=metadata))

    return enriched_chunks
