# Copilot Instructions: B2B LLM RAG API

Quick guide for AI coding agents working in this codebase.

## 30-Second Overview

**What:** Enterprise web scraping + RAG microservice (FastAPI + LangChain + Qdrant)  
**Where:** `/src` → API routes → RAG pipeline → Provider-based backends  
**How to start:** `uv sync --extra dev && docker compose up && python main.py`

## Essential Files to Know

| File | What's There | Edit When |
|------|-------------|-----------|
| `main.py` | FastAPI app bootstrap | Middleware, lifespan, global setup |
| `src/api/routes_*.py` | HTTP endpoints | Adding endpoints, schemas |
| `src/rag/providers.py` | LLM/embedding/vector DB registry | Adding new provider |
| `src/config.py` | Pydantic settings from `.env` | New config variables |
| `pyproject.toml` | Dependencies, versions | Adding packages |
| `tests/test_*.py` | Unit & integration tests | Testing features |

## Key Patterns

### 1. Provider Registry (`@embedding_provider`, `@llm_provider`)

```python
# src/rag/providers.py
@embedding_provider("my_provider")
class MyEmbeddingProvider(EmbeddingProvider):
    def embed(self, text: str) -> list[float]: ...
```

Add to `.env`: `EMBEDDING_PROVIDER=my_provider`

See [SKILL-providers.md](skills/SKILL-providers.md) for full guide.

### 2. RAG Pipeline Flow

```
Ingest: fetch → chunk → embed → vector DB
Query:  embed question → similarity search → LLM → answer + citations
```

### 3. Async Jobs via Celery

Background tasks in `src/jobs_interface/rag_background_jobs.py` → run `celery worker` separately.

## Before You Code

**Do these first:**
```bash
# 1. Setup environment
uv sync --extra dev
cp .env.example .env  # Add your API keys

# 2. Start services
docker compose up -d

# 3. Run tests to verify
pytest tests/ -v

# 4. Check it works
curl http://localhost:8000/health
```

## Common Tasks

### Add API Endpoint
1. Schema in `src/api/schemas.py`
2. Route in `src/api/routes_*.py` (use dependency injection)
3. Logic in `src/rag/` or `src/ingestion/`
4. Test in `tests/test_*.py`

### Add LLM Provider
See [SKILL-providers.md](skills/SKILL-providers.md) — 5-step checklist.

### Add Vector DB Provider
See [SKILL-providers.md](skills/SKILL-providers.md) — 6-step checklist.

### Run Tests
```bash
pytest tests/ -v                    # All tests
pytest tests/ -m "unit" -v          # Fast tests only
pytest tests/test_file.py -v -s    # Single file, debug output
```

### Test with Mocks
```python
from unittest.mock import patch

@patch('src.rag.providers.get_llm_provider')
def test_my_function(mock_provider):
    mock_provider.return_value = MagicMock()
    # Test without real LLM API calls
```

## Gotchas

1. **`uv sync --extra dev` required** — pytest not installed without it
2. **`.env` file needed** — config validation error without it
3. **Vector DB must run** — `docker compose up -d`
4. **Celery worker separate** — Background jobs need `celery worker` running
5. **Provider name case-sensitive** — `EMBEDDING_PROVIDER=openai` must match decorator name
6. **Shared instances** — Reuse `get_embedding_provider(config)`, don't create new each time

## Deployment

See [SKILL-deployment.md](skills/SKILL-deployment.md) for production setup, scaling, Kubernetes.

Quick: `docker build . && docker run -p 8000:8000 -e EMBEDDING_PROVIDER=openai ...`

## Documentation

- [README.md](../README.md) — Setup, config, providers
- [AGENTS.md](../AGENTS.md) — Full architecture guide
- [SKILL-providers.md](skills/SKILL-providers.md) — Adding providers (LLM, embeddings, vector DB)
- [SKILL-testing.md](skills/SKILL-testing.md) — Testing patterns, fixtures, mocking
- [SKILL-deployment.md](skills/SKILL-deployment.md) — Docker, K8s, monitoring, scaling

## Code Style

- **Type hints:** Use them everywhere (`def foo(x: str) -> int:`)
- **Docstrings:** Add to functions/classes
- **Error handling:** Raise meaningful exceptions, catch specific types
- **Logging:** Use `logger` from `src.alogging.instance`
- **Testing:** Mock external dependencies, test both happy path + errors

## Getting Help

1. Check existing tests (`tests/test_*.py`) for patterns
2. Read docstrings in related modules
3. See SKILL docs linked above
4. Search for similar implementations in codebase

## Environment Check

```bash
# Verify everything is installed
uv --version
python --version  # Should be 3.13+
docker --version
docker compose --version

# Test API
curl http://localhost:8000/health
```

---

**Last updated:** May 2026 | **Project:** B2B LLM RAG | **Stack:** FastAPI + LangChain + Qdrant
