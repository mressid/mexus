import hashlib
from langchain_core.documents import Document
from src.api.schemas import ExtractionContext, AnalysisContext
from src.core.rag.chunking import split_documents
from src.core.rag.embeddings import get_embeddings
from src.core.rag.vector_store import get_vector_store, upsert_documents
from src.core.ingestion.normalize import make_document_id
from src._config.config import get_settings
from src.core.persistence.job import update_job
from src.core.logging import logger

def index_site_content(ctx1: ExtractionContext, ctx2: AnalysisContext, chunk_size: int, chunk_overlap: int, name: str, url: str, task_id: str | None) -> int:
    """
    Stage 3: Storage Layer
    Splits the body text, generates embeddings, upserts to VectorDB with 
    enriched metadata, and records final stats.
    """
    settings = get_settings()
    
    # 1. Generate a stable document ID
    doc_id = make_document_id(url, ctx1.body_text)
    
    # 2. Create the source document with enriched metadata
    # We include analysis results in metadata so every chunk carries its context.
    doc = Document(
        page_content=ctx1.body_text,
        metadata={
            "document_id": doc_id,
            "title": name,
            "url": url,
            "source": "analyze",
            "technologies": ", ".join(ctx2.technologies),
            "ssl_provider": ctx2.ssl_provider,
            "dns_a_records": ", ".join(ctx1.dns_records.get("A", [])),
            "embedding_model": settings.embedding_model,
            "embedding_model_provider": settings.embedding_provider
        },
    )
    
    # 3. Split into chunks (this preserves and propagates the enriched metadata)
    chunks = split_documents([doc], chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    
    # 4. Embed and Store
    embeddings = get_embeddings(settings)
    vector_store = get_vector_store(settings=settings, embeddings=embeddings, collection_name=name or "default")
    chunk_count = upsert_documents(vector_store, chunks)
    
    # 5. Update Job With Final Results
    if task_id:
        update_job(task_id, status="completed", result={
            "chunks_upserted": chunk_count, 
            "pages_indexed": 1,
            "discovered_endpoints": len(ctx2.endpoints),
            "schemas_extracted": len(ctx2.schemas)
        })
        
    return chunk_count
