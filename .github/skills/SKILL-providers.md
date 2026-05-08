# SKILL: Adding New LLM/Embedding/Vector DB Providers

This guide helps agents extend the B2B LLM RAG system with new providers (LLMs, embeddings, vector databases).

## Quick Reference

**Provider types:**
- **Embedding provider** — Vectorizes text (OpenAI, Ollama, OpenRouter, etc.)
- **LLM provider** — Generates answers (GPT, Ollama, Gemini, etc.)
- **Vector DB provider** — Stores/retrieves embeddings (Qdrant, Chroma, etc.)

**Registry pattern:** All providers use decorator-based registration in [src/rag/providers.py](../../src/rag/providers.py).

---

## Adding an Embedding Provider

### Step 1: Create the Provider Class

Open [src/rag/providers.py](../../src/rag/providers.py) and add a new class:

```python
from langchain_your_provider import YourEmbeddingModel  # Import provider SDK

@embedding_provider("your_provider")
class YourEmbeddingProvider(EmbeddingProvider):
    """Your provider embedding model."""
    
    def __init__(self, config: Config):
        """Initialize with config and set up API client."""
        self.config = config
        # Example: self.client = YourEmbeddingModel(api_key=config.embedding_api_key)
        
    def embed(self, text: str) -> list[float]:
        """Embed a single text string into a vector."""
        # Call your provider's API
        # Example: return self.client.embed(text)
        pass
    
    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Embed multiple texts (batch for efficiency)."""
        # Implement batch embedding if provider supports it
        # Fallback: return [self.embed(t) for t in texts]
        pass
```

### Step 2: Register Required Config Variables

Update [src/config.py](../../src/config.py) to accept provider-specific settings:

```python
class Config(BaseSettings):
    # ... existing settings ...
    
    # Your Provider
    YOUR_PROVIDER_API_KEY: str = Field(default="", description="Your Provider API key")
    YOUR_PROVIDER_MODEL: str = Field(default="model-name", description="Model to use")
    YOUR_PROVIDER_BASE_URL: Optional[str] = Field(default=None, description="Base URL if custom endpoint")
```

### Step 3: Update `.env` Documentation

Add to [README.md](../../README.md) in the configuration section:

```dotenv
# Your Provider Embeddings
EMBEDDING_PROVIDER=your_provider
YOUR_PROVIDER_API_KEY=your_api_key_here
YOUR_PROVIDER_MODEL=model-name
# Optional
# YOUR_PROVIDER_BASE_URL=https://api.example.com
```

### Step 4: Install Provider SDK

Update [pyproject.toml](../../pyproject.toml):

```toml
[project]
dependencies = [
    # ... existing ...
    "langchain-your-provider>=0.1.0",  # Add provider SDK
]
```

Then install:
```bash
uv sync --extra dev
```

### Step 5: Test

Add a test in [tests/test_rag_flow.py](../../tests/test_rag_flow.py):

```python
def test_your_provider_embedding():
    """Test Your Provider embedding works."""
    config.EMBEDDING_PROVIDER = "your_provider"
    config.YOUR_PROVIDER_API_KEY = "test_key"
    
    provider = get_embedding_provider(config)
    embedding = provider.embed("test text")
    
    assert len(embedding) > 0
    assert isinstance(embedding[0], float)
```

Run tests:
```bash
pytest tests/test_rag_flow.py::test_your_provider_embedding -v
```

---

## Adding an LLM Provider

### Step 1: Create the Provider Class

Open [src/rag/providers.py](../../src/rag/providers.py):

```python
from langchain_your_provider import ChatYourProvider

@llm_provider("your_provider", "your_alias")  # Support multiple names
class YourLLMProvider(LLMProvider):
    """Your provider LLM model."""
    
    def __init__(self, config: Config):
        self.config = config
        self.llm = ChatYourProvider(
            api_key=config.llm_api_key,
            model=config.llm_model,
            # Add provider-specific settings here
        )
    
    def invoke(self, messages: list[dict], **kwargs) -> str:
        """Call LLM with message history and return response."""
        # Convert messages to provider format if needed
        response = self.llm.invoke(messages, **kwargs)
        return response.content
```

### Step 2: Register Config Variables

Update [src/config.py](../../src/config.py):

```python
class Config(BaseSettings):
    # ... existing settings ...
    
    # Your Provider LLM
    LLM_API_KEY: str = Field(default="", description="Your Provider API key")
    LLM_MODEL: str = Field(default="model-name", description="Model name")
    LLM_TEMPERATURE: float = Field(default=0.7, description="Generation temperature")
    # Other provider-specific settings
```

### Step 3: Update `.env` Documentation

Add to [README.md](../../README.md):

```dotenv
# Your Provider LLM
LLM_PROVIDER=your_provider
LLM_API_KEY=your_api_key_here
LLM_MODEL=model-name
LLM_TEMPERATURE=0.7
```

### Step 4: Install SDK

Update [pyproject.toml](../../pyproject.toml):

```toml
[project]
dependencies = [
    # ... existing ...
    "langchain-your-provider>=0.1.0",
]
```

```bash
uv sync --extra dev
```

### Step 5: Test

Add to [tests/test_rag_flow.py](../../tests/test_rag_flow.py):

```python
def test_your_provider_llm():
    """Test Your Provider LLM works."""
    config.LLM_PROVIDER = "your_provider"
    config.LLM_API_KEY = "test_key"
    config.LLM_MODEL = "model-name"
    
    provider = get_llm_provider(config)
    response = provider.invoke([
        {"role": "system", "content": "You are helpful."},
        {"role": "user", "content": "Say hello"},
    ])
    
    assert isinstance(response, str)
    assert len(response) > 0
```

Run:
```bash
pytest tests/test_rag_flow.py::test_your_provider_llm -v
```

---

## Adding a Vector Database Provider

### Step 1: Create the Provider Class

Open [src/rag/vector_store.py](../../src/rag/vector_store.py):

```python
from langchain_community.vectorstores import YourVectorStore

class YourVectorStoreProvider(VectorStore):
    """Your Vector DB provider."""
    
    def __init__(self, config: Config, embedding_provider: EmbeddingProvider):
        self.config = config
        self.embedding_provider = embedding_provider
        
        # Initialize your vector DB client
        self.client = YourVectorStore(
            connection_string=config.your_vector_db_url,
            embedding_function=self._embed_fn,
        )
    
    def _embed_fn(self, text: str) -> list[float]:
        """Embedding function for the vector DB."""
        return self.embedding_provider.embed(text)
    
    def upsert(self, documents: list[Document]) -> None:
        """Add or update documents in the vector store."""
        # Transform documents to provider format and upsert
        # Example: self.client.add_documents(documents)
        pass
    
    def search(self, query: str, top_k: int = 4) -> list[Document]:
        """Similarity search for documents."""
        # Example: results = self.client.similarity_search(query, k=top_k)
        # return [Document(...) for result in results]
        pass
    
    def delete(self, collection: str) -> None:
        """Delete all documents from a collection."""
        # Example: self.client.delete_collection(collection)
        pass
```

### Step 2: Register the Factory

Still in [src/rag/vector_store.py](../../src/rag/vector_store.py), update the factory function:

```python
def get_vector_store(config: Config, embedding_provider: EmbeddingProvider) -> VectorStore:
    """Factory to get vector store instance."""
    
    if config.vector_db_provider == "your_vector_db":
        return YourVectorStoreProvider(config, embedding_provider)
    
    # ... existing providers ...
```

### Step 3: Update Config

Add to [src/config.py](../../src/config.py):

```python
class Config(BaseSettings):
    # ... existing ...
    
    # Your Vector DB
    YOUR_VECTOR_DB_URL: str = Field(default="http://localhost:1234", description="Your Vector DB URL")
    YOUR_VECTOR_DB_API_KEY: Optional[str] = Field(default=None, description="API key if needed")
```

### Step 4: Update `.env`

Add to [README.md](../../README.md):

```dotenv
# Your Vector DB
VECTOR_DB_PROVIDER=your_vector_db
YOUR_VECTOR_DB_URL=http://localhost:1234
# Optional
# YOUR_VECTOR_DB_API_KEY=your_key
```

### Step 5: Install SDK

Update [pyproject.toml](../../pyproject.toml):

```toml
[project]
dependencies = [
    # ... existing ...
    "your-vector-db-client>=1.0.0",
]
```

```bash
uv sync --extra dev
```

### Step 6: Test

Add to [tests/test_rag_flow.py](../../tests/test_rag_flow.py):

```python
def test_your_vector_db():
    """Test Your Vector DB provider works."""
    from langchain_core.documents import Document
    
    config.VECTOR_DB_PROVIDER = "your_vector_db"
    config.YOUR_VECTOR_DB_URL = "http://localhost:1234"
    
    embedding_provider = get_embedding_provider(config)
    vector_store = get_vector_store(config, embedding_provider)
    
    # Upsert test documents
    docs = [
        Document(page_content="test content 1", metadata={"source": "test"}),
        Document(page_content="test content 2", metadata={"source": "test"}),
    ]
    vector_store.upsert(docs)
    
    # Search
    results = vector_store.search("content", top_k=2)
    assert len(results) > 0
    assert all(isinstance(doc, Document) for doc in results)
```

Run:
```bash
pytest tests/test_rag_flow.py::test_your_vector_db -v
```

---

## Common Pitfalls & Solutions

| Issue | Cause | Solution |
|-------|-------|----------|
| "Provider not found" | Decorator name mismatch | Check `@embedding_provider("name")` matches `.env` EMBEDDING_PROVIDER value |
| API key error | Config variable not read | Verify field exists in `Config` class and `.env` has the value |
| Import error | SDK not installed | Run `uv sync --extra dev` after updating pyproject.toml |
| Embedding dimension mismatch | Providers use different dimensions | Ensure all embeddings have same dimension (e.g., 384, 768, 1536) |
| Rate limiting | Provider throttled requests | Add retries in provider `__init__` using LangChain's `retry_decorator` |
| Auth failures in tests | Test keys invalid | Use real API keys for integration tests or mock with `unittest.mock` |

---

## Example: Adding Anthropic Claude as LLM

```python
# In src/rag/providers.py

from langchain_anthropic import ChatAnthropic

@llm_provider("anthropic")
class AnthropicLLMProvider(LLMProvider):
    """Anthropic Claude LLM provider."""
    
    def __init__(self, config: Config):
        self.config = config
        self.llm = ChatAnthropic(
            api_key=config.llm_api_key,
            model=config.llm_model,
            temperature=config.llm_temperature,
        )
    
    def invoke(self, messages: list[dict], **kwargs) -> str:
        response = self.llm.invoke(messages, **kwargs)
        return response.content
```

**In `.env`:**
```dotenv
LLM_PROVIDER=anthropic
LLM_API_KEY=sk-ant-...
LLM_MODEL=claude-3-5-sonnet-20241022
LLM_TEMPERATURE=0.7
```

**In `pyproject.toml`:**
```toml
dependencies = [
    # ... existing ...
    "langchain-anthropic>=0.2.0",
]
```

**Test:**
```bash
pytest tests/test_rag_flow.py -v -k "llm"
```

---

## Integration Checklist

- [ ] Provider class created in [src/rag/providers.py](../../src/rag/providers.py) or [src/rag/vector_store.py](../../src/rag/vector_store.py)
- [ ] Decorator with correct name applied
- [ ] Config variables added to [src/config.py](../../src/config.py)
- [ ] `.env` documentation added to [README.md](../../README.md)
- [ ] SDK added to [pyproject.toml](../../pyproject.toml)
- [ ] `uv sync --extra dev` run successfully
- [ ] Test written and passes
- [ ] Integration test in [tests/test_rag_flow.py](../../tests/test_rag_flow.py) passes end-to-end
