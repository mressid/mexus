# AI Agent Guide: B2B LLM RAG API

## Project Overview

**Purpose:** Enterprise web scraping + RAG (Retrieval-Augmented Generation) microservice that ingests HTML content from URLs/domains, chunks and embeds it, and answers questions with LLM-generated responses backed by source citations.

**Stack:** FastAPI + LangChain + Celery + Qdrant/Chroma + LLM providers (OpenAI/Ollama/OpenRouter)

**Quick Setup:**
```bash
uv sync --extra dev        # Install dependencies
python main.py             # Start API on :8000
docker compose up          # Infrastructure (Qdrant, Redis, MongoDB)
pytest tests/              # Run tests
```

See [README.md](README.md) for full configuration details.

---

## Architecture Guide

### Module Layout

```
src/
├── api/                  # HTTP endpoints
│  ├── routes_health.py   → /health diagnostics
│  ├── routes_ingest.py   → /ingest/urls, /ingest/crawl
│  └── routes_query.py    → /query (RAG pipeline)
├── ingestion/            # Web scraping & document processing
│  ├── crawler.py         → Domain crawling (BFS, robots.txt)
│  ├── scraper.py         → HTML fetching & parsing
│  └── normalize.py       → URL canonicalization
├── rag/                  # Core RAG pipeline
│  ├── retriever.py       → Similarity search
│  ├── generator.py       → LLM answer generation
│  ├── chunking.py        → Document splitting
│  ├── embeddings.py      → Embedding setup
│  ├── vector_store.py    → Vector DB abstraction
│  └── providers.py       → LLM/embedding factories (REGISTRY PATTERN)
├── agents/               # LangChain agents
│  └── scraping_analyser/ → Webpage schema extraction
├── jobs_interface/       # Celery async tasks
│  └── rag_background_jobs.py
├── singletons/           # Shared instances
│  └── celery_instance.py → Redis broker
├── config.py             → Pydantic settings (.env)
└── alogging/             → Logging instance
```

### Data Flow

**Ingestion Pipeline:**
```
POST /ingest/urls or /ingest/crawl
  → fetch_page() [scraper.py]
  → split_documents() [chunking.py]
  → embed & upsert to vector DB [vector_store.py]
```

**Query Pipeline:**
```
POST /query
  → retrieve_documents() [retriever.py] (similarity search)
  → generate_answer() [generator.py] (LLM invoke)
  → return QueryResponse with citations
```

---

## Key Patterns & Conventions

### 1. Provider Registry Pattern (`src/rag/providers.py`)

Pluggable provider system for LLMs and embeddings:

```python
@embedding_provider("openai")
class OpenAIEmbeddingProvider(EmbeddingProvider): ...

@llm_provider("openai", "openai_compatible")  
class OpenAILLMProvider(LLMProvider): ...
```

**To add a new provider:**
- Subclass `EmbeddingProvider` or `LLMProvider` in `providers.py`
- Decorate with `@embedding_provider(...)` or `@llm_provider(...)`
- Reference by name in `.env` (`EMBEDDING_PROVIDER`, `LLM_PROVIDER`)

**Supported providers:**
- Embeddings: OpenAI, OpenRouter, Ollama
- LLM: OpenAI, OpenRouter, Ollama, Google Gemini
- Vector DB: Qdrant (primary), Chroma (fallback)

See [SKILL-providers.md](.github/skills/SKILL-providers.md) for step-by-step provider extension guide.

### 2. RAG Pipeline Architecture

- **Retriever** ([retriever.py](src/rag/retriever.py)): Embeds query, searches vector DB, returns top-k docs
- **Generator** ([generator.py](src/rag/generator.py)): Builds prompt from retrieved docs, invokes LLM
- **Metadata**: Each document carries `source`, `url`, `chunk_index` for citations
- **Chunk Size**: Configurable in [chunking.py](src/rag/chunking.py) (default ~500 tokens)

### 3. Document Normalization

- URLs are canonicalized in [normalize.py](src/ingestion/normalize.py)
- Duplicates prevented via URL hashing before ingestion
- HTML is parsed and cleaned by [scraper.py](src/ingestion/scraper.py)

### 4. Async Background Jobs (Celery)

- Heavy lifting (long document analysis) delegated to Celery tasks in [rag_background_jobs.py](src/jobs_interface/rag_background_jobs.py)
- Redis broker via [celery_instance.py](src/singletons/celery_instance.py)
- LangChain agent for webpage schema extraction via `analyse_documents` task

---

## Configuration & Setup

**Environment (.env):**
- All config via `.env` file (Pydantic `BaseSettings` in [config.py](src/config.py))
- Provider keys: `EMBEDDING_API_KEY`, `LLM_API_KEY`
- Service URLs: `QDRANT_URL`, `CHROMA_HOST:PORT`, `OPENROUTER_BASE_URL`
- Tuning: `REQUEST_TIMEOUT_SECONDS`, `CRAWL_DELAY_SECONDS`, `DEFAULT_TOP_K`

**Docker Compose:**
- Spins up Qdrant, Redis, MongoDB
- API runs on `:8000`
- Use `docker compose up --build` for fresh start

---

## Common Tasks for Agents

### Add a New API Endpoint
1. Define request/response schemas in [schemas.py](src/api/schemas.py)
2. Add route in [routes_ingest.py](src/api/routes_ingest.py) or [routes_query.py](src/api/routes_query.py)
3. Call business logic from `src/rag/` or `src/ingestion/`
4. Add test in `tests/test_*.py`

### Modify the Chunking Strategy
- Edit [chunking.py](src/rag/chunking.py)
- Adjust separator, chunk size, overlap
- Test impact on retrieval quality in [tests/test_rag_flow.py](tests/test_rag_flow.py)

### Add Support for a New LLM
See [SKILL-providers.md](SKILL-providers.md) for detailed guide.

### Support a New Vector DB
See [SKILL-providers.md](SKILL-providers.md) for detailed guide.

---

## Developer Gotchas & Tips

**1. Dependencies are in optional groups:**
```bash
uv sync --extra dev  # Includes pytest
# Without --extra dev, pytest won't be available
```

**2. `.env` file required:**
- No `.env` → config validation error on startup
- Use `.env.example` as template if present

**3. Vector DB must be running:**
- Qdrant/Chroma down → ingestion/query will hang or fail
- Use `docker compose up` to start infrastructure

**4. LLM API keys needed:**
- OpenAI, OpenRouter, or Ollama configured in `.env`
- Missing keys → runtime error on first LLM call

**5. Celery worker must run separately:**
```bash
celery -A src.singletons.celery_instance worker
```
- API boots fine without worker, but async jobs won't execute

**6. URL canonicalization:**
- Query parameters stripped, fragments removed
- Same content under different URLs = single storage
- See [normalize.py](src/ingestion/normalize.py) for exact rules

**7. Chunking overlap matters:**
- Default overlap ~100 tokens
- Affects retrieval quality and vector DB size
- Adjust in [chunking.py](src/rag/chunking.py) based on domain

---

## Testing

**Test files:**
- [tests/test_ingestion.py](tests/test_ingestion.py) — Scraper, crawler, normalization
- [tests/test_rag_flow.py](tests/test_rag_flow.py) — Retriever, generator, end-to-end RAG
- [tests/test_rag_background_jobs.py](tests/test_rag_background_jobs.py) — Celery tasks

**Run tests:**
```bash
uv sync --extra dev
pytest tests/ -v
```

**Environment for tests:**
- Uses `.env` (or defaults if missing)
- May need local vector DB running or mocked
- Check test file headers for fixtures

See [SKILL-testing.md](.github/skills/SKILL-testing.md) for testing best practices and workflows.

---

## Deployment & DevOps

See [SKILL-deployment.md](.github/skills/SKILL-deployment.md) for containerization, scaling, monitoring, and CI/CD setup.

---

## Quick Reference: File Map

| File | Purpose | Edit for... |
|------|---------|-------------|
| [main.py](main.py) | FastAPI app initialization | App setup, middleware |
| [src/config.py](src/config.py) | Pydantic settings loader | New config options |
| [src/api/routes_*.py](src/api/) | HTTP endpoints | New endpoints, validation |
| [src/rag/providers.py](src/rag/providers.py) | LLM/embedding factories | New providers |
| [src/rag/chunking.py](src/rag/chunking.py) | Document splitting strategy | Chunk size, overlap |
| [src/ingestion/crawler.py](src/ingestion/crawler.py) | Domain crawling logic | Crawl depth, filtering |
| [pyproject.toml](pyproject.toml) | Dependencies, build config | New packages, versions |
| [.env (template)](README.md) | Runtime configuration | See README for all options |

---

## Links to Documentation

- [README.md](README.md) — Setup, environment variables, provider configuration
- [chainlit.md](chainlit.md) — Chat UI setup (if using Chainlit integration)
- [Dockerfile](Dockerfile), [docker-compose.yml](docker-compose.yml) — Container orchestration
- [SKILL-providers.md](.github/skills/SKILL-providers.md) — Adding new LLM/embedding/vector DB providers
- [SKILL-testing.md](.github/skills/SKILL-testing.md) — Testing strategies and best practices
- [SKILL-deployment.md](.github/skills/SKILL-deployment.md) — Production deployment, scaling, monitoring
