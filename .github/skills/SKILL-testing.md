# SKILL: Testing Workflows & Best Practices

This guide helps agents write, run, and maintain effective tests for the B2B LLM RAG system.

## Test Structure

### Test Files Overview

| File | Focus | When to Edit |
|------|-------|--------------|
| [tests/test_ingestion.py](../../tests/test_ingestion.py) | Scraper, crawler, URL normalization | Adding ingestion features |
| [tests/test_rag_flow.py](../../tests/test_rag_flow.py) | Retriever, generator, end-to-end RAG | Adding RAG pipeline features |
| [tests/test_rag_background_jobs.py](../../tests/test_rag_background_jobs.py) | Celery tasks, async operations | Adding background jobs |

---

## Setup: Running Tests

### Prerequisites

```bash
# Install dev dependencies (includes pytest)
uv sync --extra dev

# Start infrastructure (Qdrant, Redis, MongoDB)
docker compose up -d
```

### Run All Tests

```bash
# Run all tests with verbose output
pytest tests/ -v

# Run with coverage report
pytest tests/ --cov=src --cov-report=html

# Run specific test file
pytest tests/test_rag_flow.py -v

# Run specific test function
pytest tests/test_rag_flow.py::test_retrieve_documents -v

# Run tests matching a pattern
pytest tests/ -k "embedding" -v
```

### Run Tests Without Docker

Some tests may work without infrastructure running:

```bash
# Unit tests only (mocked dependencies)
pytest tests/ -v -m "unit"

# Integration tests (require Docker)
pytest tests/ -v -m "integration"
```

---

## Test Categories

### 1. Unit Tests (Fast, Isolated)

Test individual functions without external dependencies. Use mocks for external services.

**Example:**

```python
# tests/test_ingestion.py

import pytest
from unittest.mock import Mock, patch
from src.ingestion.normalize import normalize_url

def test_normalize_url_removes_query_params():
    """Unit test: URL normalization strips query parameters."""
    result = normalize_url("https://example.com/page?v=1&sort=asc")
    assert result == "https://example.com/page"

def test_normalize_url_removes_fragments():
    """Unit test: URL normalization strips fragments."""
    result = normalize_url("https://example.com/page#section")
    assert result == "https://example.com/page"

@patch('src.ingestion.scraper.fetch_page')
def test_scraper_handles_404(mock_fetch):
    """Unit test: Scraper handles HTTP 404 gracefully."""
    mock_fetch.return_value = None  # Simulate 404
    
    from src.ingestion.scraper import scrape_url
    result = scrape_url("https://example.com/notfound")
    
    assert result is None
    mock_fetch.assert_called_once()
```

**Mark as unit test:**

```python
@pytest.mark.unit
def test_something():
    pass
```

Run only unit tests:
```bash
pytest tests/ -m "unit" -v
```

### 2. Integration Tests (Slower, Real Dependencies)

Test components working together with real services (Qdrant, LLM APIs, etc.).

**Example:**

```python
# tests/test_rag_flow.py

import pytest
from src.config import Config
from src.rag.retriever import retrieve_documents
from src.rag.vector_store import get_vector_store
from src.rag.embeddings import get_embedding_provider

@pytest.mark.integration
def test_end_to_end_ingestion_and_query(config_with_env):
    """Integration test: Ingest documents and query them."""
    from langchain_core.documents import Document
    
    # Setup
    embedding_provider = get_embedding_provider(config_with_env)
    vector_store = get_vector_store(config_with_env, embedding_provider)
    
    # Ingest documents
    docs = [
        Document(page_content="Qdrant is a vector database", metadata={"source": "wiki"}),
        Document(page_content="PostgreSQL is a relational database", metadata={"source": "wiki"}),
    ]
    vector_store.upsert(docs)
    
    # Query
    results = retrieve_documents(vector_store, "What is Qdrant?", top_k=2)
    
    # Assert
    assert len(results) == 2
    assert "Qdrant" in results[0].page_content
```

Mark as integration:
```python
@pytest.mark.integration
def test_something():
    pass
```

Run only integration tests:
```bash
pytest tests/ -m "integration" -v
```

### 3. End-to-End Tests (Full Flow)

Test complete user workflows from HTTP request to response.

**Example:**

```python
# tests/test_rag_flow.py

@pytest.mark.integration
def test_full_ingest_and_query_flow(client, config_with_env):
    """E2E test: Full ingest → query workflow."""
    
    # Step 1: Ingest URLs
    ingest_response = client.post(
        "/ingest/urls",
        json={
            "urls": ["https://example.com/page1", "https://example.com/page2"],
            "collection": "test_collection"
        }
    )
    assert ingest_response.status_code == 200
    
    # Step 2: Query
    query_response = client.post(
        "/query",
        json={
            "query": "What is on the pages?",
            "collection": "test_collection",
            "top_k": 2
        }
    )
    assert query_response.status_code == 200
    assert "answer" in query_response.json()
    assert len(query_response.json()["citations"]) > 0
```

---

## Fixtures: Reusable Test Components

### Config Fixture

```python
# tests/conftest.py

import pytest
from src.config import Config

@pytest.fixture
def config_with_env(monkeypatch):
    """Config fixture with test environment variables."""
    monkeypatch.setenv("EMBEDDING_PROVIDER", "openai")
    monkeypatch.setenv("EMBEDDING_API_KEY", "sk-test-key")
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("LLM_API_KEY", "sk-test-key")
    monkeypatch.setenv("VECTOR_DB_PROVIDER", "qdrant")
    monkeypatch.setenv("QDRANT_URL", "http://localhost:6333")
    
    return Config()
```

### HTTP Client Fixture (FastAPI TestClient)

```python
# tests/conftest.py

from fastapi.testclient import TestClient
from main import app

@pytest.fixture
def client():
    """HTTP client for testing API endpoints."""
    return TestClient(app)
```

### Vector Store Fixture

```python
# tests/conftest.py

@pytest.fixture
def vector_store(config_with_env):
    """Vector store instance for tests."""
    from src.rag.embeddings import get_embedding_provider
    from src.rag.vector_store import get_vector_store
    
    embedding_provider = get_embedding_provider(config_with_env)
    return get_vector_store(config_with_env, embedding_provider)
```

Use fixtures in tests:

```python
def test_my_function(client, config_with_env, vector_store):
    """Test using fixtures."""
    response = client.post("/query", json={"query": "test"})
    assert response.status_code == 200
```

---

## Mocking External Services

### Mock API Responses

```python
from unittest.mock import patch, MagicMock

@patch('langchain_openai.ChatOpenAI.invoke')
def test_generator_formats_response(mock_invoke):
    """Test generator with mocked LLM response."""
    mock_invoke.return_value = MagicMock(content="Generated answer")
    
    from src.rag.generator import generate_answer
    result = generate_answer(
        context="Some context",
        question="What?",
        llm_provider=MagicMock()
    )
    
    assert result == "Generated answer"
    mock_invoke.assert_called_once()
```

### Mock Vector DB

```python
@patch('src.rag.vector_store.QdrantVectorStore.similarity_search')
def test_retriever_with_mock_db(mock_search):
    """Test retriever with mocked vector DB."""
    from langchain_core.documents import Document
    
    mock_search.return_value = [
        Document(page_content="result 1", metadata={"source": "test"}),
    ]
    
    from src.rag.retriever import retrieve_documents
    results = retrieve_documents(MagicMock(), "query", top_k=1)
    
    assert len(results) == 1
```

### Mock HTTP Requests

```python
from unittest.mock import patch

@patch('httpx.get')
def test_scraper_handles_network_error(mock_get):
    """Test scraper error handling."""
    mock_get.side_effect = Exception("Network error")
    
    from src.ingestion.scraper import scrape_url
    result = scrape_url("https://example.com")
    
    # Scraper should handle gracefully
    assert result is None
```

---

## Common Test Patterns

### Testing Async Celery Tasks

```python
# tests/test_rag_background_jobs.py

from celery.result import EagerResult
from src.singletons.celery_instance import celery_app

@pytest.fixture
def celery_config():
    """Configure Celery for testing (eager mode)."""
    celery_app.conf.update(task_always_eager=True)
    return celery_app

@pytest.mark.integration
def test_analyse_documents_task(celery_config):
    """Test background job task."""
    from src.jobs_interface.rag_background_jobs import analyse_documents
    
    result = analyse_documents.delay(
        document_content="Test document",
        collection="test"
    )
    
    # In eager mode, result is available immediately
    assert result.successful()
```

### Testing API Error Responses

```python
def test_query_missing_required_field(client):
    """Test API validation errors."""
    response = client.post(
        "/query",
        json={}  # Missing required 'query' field
    )
    
    assert response.status_code == 422  # Validation error
    assert "query" in response.json()["detail"][0]["loc"]
```

### Testing Pagination/Limits

```python
def test_crawl_respects_depth_limit(config_with_env):
    """Test crawler stops at configured depth."""
    from src.ingestion.crawler import crawl_domain
    
    config_with_env.CRAWL_MAX_DEPTH = 2
    
    urls = list(crawl_domain("https://example.com", max_depth=2))
    
    # Verify depth limit respected
    assert len(urls) < 1000  # Reasonable limit
```

---

## Debugging Tests

### Print Debug Info

```python
def test_something(caplog):
    """Test with debug logging."""
    import logging
    caplog.set_level(logging.DEBUG)
    
    # Your test code
    
    # View logs
    print(caplog.text)
```

### Stop on First Failure

```bash
# Stop pytest after first failure
pytest tests/ -x
```

### Run Single Test with Print Statements

```bash
# Show print output even if test passes
pytest tests/test_file.py::test_name -v -s
```

### Use PDB Debugger

```python
def test_something():
    import pdb; pdb.set_trace()  # Debugger will pause here
    # Inspect variables, step through code
```

---

## Performance Testing

### Test Query Latency

```python
import time

@pytest.mark.integration
def test_query_latency(vector_store):
    """Test query completes within SLA."""
    start = time.time()
    
    results = vector_store.search("query", top_k=4)
    
    elapsed = time.time() - start
    assert elapsed < 1.0  # Must complete in under 1 second
```

### Test Bulk Ingestion

```python
@pytest.mark.integration
def test_ingest_1000_documents(vector_store, benchmark):
    """Test ingestion performance with 1000 docs."""
    from langchain_core.documents import Document
    
    docs = [
        Document(page_content=f"Content {i}", metadata={"source": f"doc_{i}"})
        for i in range(1000)
    ]
    
    # benchmark() runs the function multiple times and measures time
    result = benchmark(lambda: vector_store.upsert(docs))
    
    # Result includes timing statistics
    assert result is not None
```

Install benchmark:
```bash
pip install pytest-benchmark
```

---

## Coverage & Quality

### Generate Coverage Report

```bash
# Run tests with coverage
pytest tests/ --cov=src --cov-report=html

# View HTML report
open htmlcov/index.html
```

### Coverage Thresholds

Configure in [pyproject.toml](../../pyproject.toml):

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "--cov=src --cov-report=term-missing --cov-fail-under=80"
```

This fails the build if coverage drops below 80%.

---

## CI/CD Integration

### GitHub Actions Example

```yaml
# .github/workflows/test.yml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    services:
      qdrant:
        image: qdrant/qdrant:latest
        options: --health-cmd "curl -f http://localhost:6333" --health-interval 10s --health-timeout 5s --health-retries 5
        ports:
          - 6333:6333

    steps:
      - uses: actions/checkout@v3
      - uses: astral-sh/setup-uv@v1
      - run: uv sync --extra dev
      - run: pytest tests/ -v
```

---

## Test Checklist for New Features

- [ ] Unit tests written for core logic
- [ ] Mocks used for external dependencies
- [ ] Integration tests written for API endpoints
- [ ] Edge cases tested (empty inputs, errors, timeouts)
- [ ] Error responses tested (400, 404, 500)
- [ ] All tests pass locally
- [ ] Coverage maintained above 80%
- [ ] No flaky tests (run 3+ times to verify)
- [ ] Docstrings added to test functions
- [ ] CI/CD pipeline green

---

## Common Issues & Solutions

| Issue | Cause | Solution |
|-------|-------|----------|
| "Import not found" | Test not in PYTHONPATH | Run `uv sync` or pytest from project root |
| "Vector DB connection refused" | Qdrant not running | Run `docker compose up -d` |
| "API key not found" | `.env` missing | Create `.env` with test keys or use fixtures |
| "Flaky test" | Timing or race condition | Add retry logic or increase timeouts |
| "Mock not called" | Mock attached to wrong path | Use `@patch('full.module.path.function')` |
| "Test takes too long" | Integration test in unit suite | Add `@pytest.mark.integration` and skip in fast runs |

---

## Quick Reference

```bash
# Run all tests
pytest tests/ -v

# Run specific test
pytest tests/test_file.py::test_function -v

# Run with coverage
pytest tests/ --cov=src --cov-report=html

# Run fast unit tests only
pytest tests/ -m "unit" -v

# Run slow integration tests
pytest tests/ -m "integration" -v

# Debug single test
pytest tests/test_file.py::test_function -v -s

# Stop on first failure
pytest tests/ -x

# Show which tests are slow
pytest tests/ --durations=10
```
