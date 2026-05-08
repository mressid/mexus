import hashlib

from fastapi import APIRouter, BackgroundTasks, HTTPException
import httpx
from langchain_core.documents import Document
from langchain.messages import HumanMessage

from src.api.schemas import AnalyzeDocumentRequest, IngestCrawlRequest, IngestResponse, IngestUrlsRequest
from src._config.config import get_settings
from src.atoms.ingestion.crawler import crawl_domain
from src.atoms.ingestion.scraper import fetch_page, page_to_document
from src.atoms.rag.chunking import split_documents
from src.atoms.rag.embeddings import get_embeddings
from src.atoms.rag.vector_store import get_vector_store, upsert_documents
from src.atoms.agents.scraping_analyser.scraping_analyzer_agent import get_analyzer_agent
from src.atoms.jobs_interface.rag_background_jobs import analyse_documents
from src.atoms.alogging import logger

router = APIRouter(prefix="/ingest", tags=["ingest"])


def _index_documents(
    documents: list[Document],
    collection_name: str,
    chunk_size: int,
    chunk_overlap: int,
) -> IngestResponse:
    settings = get_settings()
    chunks = split_documents(documents, chunk_size=chunk_size, chunk_overlap=chunk_overlap)

    embeddings = get_embeddings(settings)
    vector_store = get_vector_store(
        settings=settings,
        embeddings=embeddings,
        collection_name=collection_name,
    )
    chunk_count = upsert_documents(vector_store, chunks)

    return IngestResponse(
        pages_indexed=len(documents),
        chunks_upserted=chunk_count,
        collection_name=collection_name,
    )


@router.post("/urls", response_model=IngestResponse)
def ingest_urls(payload: IngestUrlsRequest) -> IngestResponse:
    settings = get_settings()
    documents: list[Document] = []

    for url in payload.urls:
        try:
            page = fetch_page(str(url), settings)
            logger.info(f"Fetched {url} with title: {page.title}")
            documents.append(page_to_document(page))
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Failed to fetch {url}: {exc}") from exc

    try:
        return _index_documents(
            documents=documents,
            collection_name=payload.collection_name,
            chunk_size=payload.chunk_size,
            chunk_overlap=payload.chunk_overlap,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to index documents: {exc}") from exc


@router.post("/crawl", response_model=IngestResponse)
def ingest_crawl(payload: IngestCrawlRequest) -> IngestResponse:
    settings = get_settings()
    crawled_pages = crawl_domain(
        seed_url=str(payload.seed_url),
        settings=settings,
        max_pages=payload.max_pages,
        max_depth=payload.max_depth,
        respect_robots=payload.respect_robots,
    )

    documents = [page_to_document(page, crawl_depth=depth) for page, depth in crawled_pages]

    try:
        return _index_documents(
            documents=documents,
            collection_name=payload.collection_name,
            chunk_size=payload.chunk_size,
            chunk_overlap=payload.chunk_overlap,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to index crawl results: {exc}") from exc

@router.post("/analyse-document")
def analyse_docuement(payload: AnalyzeDocumentRequest):
    url = payload.url
    name = payload.name
    chunk_size = payload.chunk_size
    chunk_overlap = payload.chunk_overlap
    metadata = payload.metadata
    settings = get_settings()
    headers = {"User-Agent": settings.user_agent}
    timeout = httpx.Timeout(settings.request_timeout_seconds)

    with httpx.Client(follow_redirects=True, headers=headers, timeout=timeout) as client:
        response = client.get(url)
        response.raise_for_status()
    content = response.text
    job = analyse_documents.delay(content, chunk_size, chunk_overlap, name, url)
    return {
        "status": "STARTING",
        "jobId": job.id
    }

# background task template 
