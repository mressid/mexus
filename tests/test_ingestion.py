from src.ingestion.normalize import canonicalize_url, is_same_domain
from src.rag.chunking import split_documents
from langchain_core.documents import Document


def test_canonicalize_url_normalizes_case_and_query_order() -> None:
    url = "HTTPS://Example.com/path/?b=2&a=1"
    assert canonicalize_url(url) == "https://example.com/path?a=1&b=2"


def test_same_domain_check() -> None:
    assert is_same_domain("https://example.com/about", "https://example.com")
    assert not is_same_domain("https://other.com/about", "https://example.com")


def test_split_documents_adds_chunk_metadata() -> None:
    doc = Document(
        page_content="A" * 1800,
        metadata={"document_id": "doc-123", "url": "https://example.com"},
    )

    chunks = split_documents([doc], chunk_size=500, chunk_overlap=50)

    assert len(chunks) > 2
    assert all("chunk_id" in chunk.metadata for chunk in chunks)
    assert all("chunk_index" in chunk.metadata for chunk in chunks)
