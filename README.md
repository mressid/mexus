# B2B Scraping RAG API

RAG application that:
- Scrapes static web pages from explicit URLs or a bounded same-domain crawl.
- Cleans and chunks content.
- Stores embeddings in a pluggable vector database (Qdrant or Chroma).
- Answers questions through retrieval + generation with source citations.

## Features

- `POST /ingest/urls`: ingest a manual list of URLs.
- `POST /ingest/crawl`: crawl and ingest from a seed URL (same-domain only).
- `POST /query`: retrieve relevant chunks and generate grounded answers.
- `GET /health`: runtime diagnostics.

## Setup

1. Create and activate your virtual environment.
2. Install dependencies.

```bash
uv sync --extra dev
```

3. Configure environment variables in `.env`:

```dotenv
APP_ENV=dev

# Embeddings
EMBEDDING_PROVIDER=openai
EMBEDDING_API_KEY=your_embedding_api_key
EMBEDDING_MODEL=text-embedding-3-small
# Optional for OpenRouter or other OpenAI-compatible providers
# EMBEDDING_BASE_URL=https://openrouter.ai/api/v1

# Generation
LLM_PROVIDER=openai
LLM_API_KEY=your_llm_api_key
LLM_MODEL=gpt-4o-mini
# Optional for OpenRouter or other OpenAI-compatible providers
# LLM_BASE_URL=https://openrouter.ai/api/v1

CHROMA_HOST=localhost
CHROMA_PORT=8001
CHROMA_SSL=false

# Vector DB
VECTOR_DB_PROVIDER=qdrant
QDRANT_URL=http://localhost:6333
QDRANT_API_KEY=
QDRANT_PREFER_GRPC=false

# Optional legacy Chroma fallback
# VECTOR_DB_PROVIDER=chroma
# CHROMA_HOST=localhost
# CHROMA_PORT=8001
# CHROMA_SSL=false

DEFAULT_COLLECTION=default
REQUEST_TIMEOUT_SECONDS=15
CRAWL_DELAY_SECONDS=0.2
USER_AGENT=B2B-RAG-Bot/1.0
DEFAULT_TOP_K=4
```

## Run With Docker Compose

This project uses Qdrant as the default vector DB service.

```bash
docker compose up --build
```

Services:
- API: `http://localhost:8000`
- Qdrant: `http://localhost:6333`

Supported providers:
- `openai`: Standard OpenAI API usage.
- `openrouter`: Dedicated OpenRouter provider for both embeddings and LLM.
- `openai_compatible`: OpenAI-style APIs (for example OpenRouter, local gateways).
- `ollama`: Local Ollama runtime for both chat and embeddings.

Supported vector DB providers:
- `qdrant`: Qdrant server via `QDRANT_URL` (default).
- `chroma`: Chroma server via `CHROMA_HOST` / `CHROMA_PORT`.

OpenRouter embeddings + LLM example:

```dotenv
EMBEDDING_PROVIDER=openrouter
EMBEDDING_MODEL=text-embedding-3-small

LLM_PROVIDER=openrouter
LLM_MODEL=openai/gpt-4o-mini

OPENROUTER_API_KEY=your_openrouter_key
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
```

Ollama example:

```dotenv
EMBEDDING_PROVIDER=ollama
EMBEDDING_MODEL=nomic-embed-text
EMBEDDING_BASE_URL=http://localhost:11434

LLM_PROVIDER=ollama
LLM_MODEL=qwen3:8b
LLM_BASE_URL=http://localhost:11434
```

## Run

```bash
uv run python main.py
```

API docs: `http://localhost:8000/docs`

## API Examples

Ingest explicit URLs:

```bash
curl -X POST http://localhost:8000/ingest/urls \
  -H "content-type: application/json" \
  -d '{
    "urls": ["https://example.com"],
    "collection_name": "demo",
    "chunk_size": 900,
    "chunk_overlap": 150
  }'
```

Ingest by crawl:

```bash
curl -X POST http://localhost:8000/ingest/crawl \
  -H "content-type: application/json" \
  -d '{
    "seed_url": "https://example.com",
    "max_pages": 10,
    "max_depth": 2,
    "respect_robots": true,
    "collection_name": "demo"
  }'
```

Query:

```bash
curl -X POST http://localhost:8000/query \
  -H "content-type: application/json" \
  -d '{
    "question": "What products does this company offer?",
    "collection_name": "demo",
    "top_k": 4
  }'
```

## Test

```bash
uv run pytest
```

## Notes

- v1 supports static HTML pages only.
- JS-rendered pages are not supported yet.
- Re-ingestion is deduplicated by deterministic chunk IDs.
