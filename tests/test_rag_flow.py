import os

from fastapi.testclient import TestClient
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings

from src._config.config import get_settings


class DummyEmbeddings(Embeddings):
    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed(text)

    @staticmethod
    def _embed(text: str) -> list[float]:
        code_sum = float(sum(ord(ch) for ch in text) % 997)
        return [code_sum / 997.0, float(len(text) % 113) / 113.0, 0.5]


def test_ingest_then_query_round_trip(monkeypatch) -> None:
    os.environ["CHROMA_HOST"] = "localhost"
    os.environ["CHROMA_PORT"] = "8001"
    get_settings.cache_clear()

    from main import create_app
    from src.api import routes_ingest, routes_query
    from src.atoms.ingestion.scraper import ScrapedPage

    def fake_fetch_page(url: str, settings) -> ScrapedPage:
        return ScrapedPage(
            url=url,
            title="Acme Pricing",
            text="Acme offers B2B annual plans with onboarding support.",
            html="<html></html>",
        )

    monkeypatch.setattr(routes_ingest, "fetch_page", fake_fetch_page)
    monkeypatch.setattr(routes_ingest, "get_embeddings", lambda settings: DummyEmbeddings())
    monkeypatch.setattr(routes_ingest, "get_vector_store", lambda settings, embeddings, collection_name: object())
    monkeypatch.setattr(routes_ingest, "upsert_documents", lambda vector_store, documents: len(documents))
    monkeypatch.setattr(routes_query, "generate_answer", lambda q, d, s: "Acme offers annual B2B plans.")
    monkeypatch.setattr(routes_query, "retrieve_documents", lambda question, settings, collection_name, top_k: [
        Document(
            page_content="Acme offers B2B annual plans with onboarding support.",
            metadata={
                "url": "https://example.com/pricing",
                "title": "Acme Pricing",
                "chunk_id": "chunk-1",
            },
        )
    ])

    app = create_app()
    client = TestClient(app)

    ingest_response = client.post(
        "/ingest/urls",
        json={"urls": ["https://example.com/pricing"], "collection_name": "demo"},
    )
    assert ingest_response.status_code == 200
    assert ingest_response.json()["pages_indexed"] == 1

    query_response = client.post(
        "/query",
        json={"question": "What does Acme offer?", "collection_name": "demo", "top_k": 3},
    )
    assert query_response.status_code == 200

    data = query_response.json()
    assert "annual" in data["answer"].lower()
    assert data["citations"][0]["url"] == "https://example.com/pricing"
