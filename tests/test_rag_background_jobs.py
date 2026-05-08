import hashlib
from types import SimpleNamespace

from langchain_core.documents import Document

from src.atoms.jobs_interface import rag_background_jobs


class FakeAnalyzer:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    def invoke(self, payload: dict) -> str:
        self.calls.append(payload)
        return f"response-{len(self.calls)}"


def test_analyse_documents_splits_and_limits_to_five_chunks(monkeypatch) -> None:
    fake_settings = SimpleNamespace(
        embedding_model="text-embedding-test",
        embedding_provider="provider-test",
    )
    fake_analyzer = FakeAnalyzer()
    captured_docs: list[Document] = []
    sleep_calls: list[float] = []

    def fake_split_documents(
        documents: list[Document], chunk_size: int, chunk_overlap: int
    ) -> list[str]:
        captured_docs.extend(documents)
        assert chunk_size == 200
        assert chunk_overlap == 20
        return [f"chunk-{idx}" for idx in range(1, 8)]

    monkeypatch.setattr(rag_background_jobs, "get_settings", lambda: fake_settings)
    monkeypatch.setattr(rag_background_jobs, "split_documents", fake_split_documents)
    monkeypatch.setattr(
        rag_background_jobs, "get_analyzer_agent", lambda settings: fake_analyzer
    )
    monkeypatch.setattr(rag_background_jobs.random, "randint", lambda a, b: 5)
    monkeypatch.setattr(
        rag_background_jobs.time, "sleep", lambda seconds: sleep_calls.append(seconds)
    )

    result = rag_background_jobs.analyse_documents.run(
        content="One two three",
        chunk_size=200,
        chunk_overlap=20,
        name="My Title",
        url="https://example.com/doc",
    )

    assert result == [
        "response-1",
        "response-2",
        "response-3",
        "response-4",
        "response-5",
    ]
    assert len(fake_analyzer.calls) == 5
    assert sleep_calls == [1.5, 1.5, 1.5, 1.5, 1.5]

    assert len(captured_docs) == 1
    doc = captured_docs[0]
    expected_chunk_id = hashlib.sha256(b"manual::1::One two three").hexdigest()
    assert doc.metadata["chunk_id"] == expected_chunk_id
    assert doc.metadata["title"] == "My Title"
    assert doc.metadata["url"] == "https://example.com/doc"
    assert doc.metadata["source"] == "analyze"
    assert doc.metadata["chunk_index"] == 1
    assert doc.metadata["embedding_model"] == "text-embedding-test"
    assert doc.metadata["embedding_model_provider"] == "provider-test"

    first_messages = fake_analyzer.calls[0]["messages"]
    assert first_messages[0]["content"] == "Document chunk context: chunk-1"
    assert "job elememt" in first_messages[1]["content"]
