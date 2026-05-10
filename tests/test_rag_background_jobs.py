from src.core.tasks import rag_background_jobs
from src.api.schemas import ExtractionContext, AnalysisContext
from contextlib import contextmanager

def test_analyse_documents_orchestrates_stages(monkeypatch) -> None:
    # 1. Mock inputs and expected outputs
    fake_ctx1 = ExtractionContext(
        body_text="fake body", raw_html="<html><body>fake body</body></html>", links=[], script_text="", html_metadata="", http_headers={}, dns_records={}
    )
    fake_ctx2 = AnalysisContext(item_type="job", schemas=[{"name": "test"}], endpoints=[], technologies=[], ssl_provider="")
    
    # 2. Track calls
    called_stages = []

    def mock_extract(content, url, http_headers):
        called_stages.append("extract")
        assert content == "One two three"
        assert url == "https://example.com/doc"
        assert http_headers == {"X-test": "123"}
        return fake_ctx1

    def mock_analyze(ctx1, url):
        called_stages.append("analyze")
        assert ctx1 == fake_ctx1
        assert url == "https://example.com/doc"
        return fake_ctx2

    def mock_store(ctx1, ctx2, chunk_size, chunk_overlap, name, url, task_id):
        called_stages.append("store")
        assert ctx1 == fake_ctx1
        assert ctx2 == fake_ctx2
        assert chunk_size == 200
        assert chunk_overlap == 20
        assert name == "My Title"
        assert url == "https://example.com/doc"
        return 5 # returns chunk_count

    # 3. Patch the orchestrated stages
    monkeypatch.setattr(rag_background_jobs, "extract_site_context", mock_extract)
    monkeypatch.setattr(rag_background_jobs, "analyze_site_content", mock_analyze)
    monkeypatch.setattr(rag_background_jobs, "index_site_content", mock_store)

    # 4. Mock job lifecycle
    @contextmanager
    def mock_job_lifecycle(job_id, meta=None):
        yield
    
    monkeypatch.setattr(rag_background_jobs, "job_lifecycle", mock_job_lifecycle)

    # 5. Execute
    result = rag_background_jobs.analyse_documents.run(
        content="One two three",
        chunk_size=200,
        chunk_overlap=20,
        name="My Title",
        url="https://example.com/doc",
        http_headers={"X-test": "123"}
    )

    # 6. Assertions
    assert called_stages == ["extract", "analyze", "store"]
    assert result == {"chunks_upserted": 5}

