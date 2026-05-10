

from src._config.singletons.celery_instance import app
from celery import current_task
from src.core.persistence.job import job_lifecycle
from src.core.persistence.extraction import upsert_extraction_data
from src.core.persistence.analysis import upsert_analysis_data
from src.core.logging import logger

from src.stages.extraction import extract_site_context
from src.stages.analysis import analyze_site_content
from src.stages.indexing import index_site_content


@app.task(
    name='analyse_document',
    retry_backoff=True,
    retry_kwargs={"max_retries": 3}
)
def analyse_documents(content: str, chunk_size: int, chunk_overlap: int, name: str, url: str, http_headers: dict = None):
    try:
        task_id = current_task.request.id
    except Exception:
        task_id = None

    with job_lifecycle(task_id, meta={"url": url, "name": name}):
        # Phase 1: Extraction Layer
        logger.info(f"Stage 1: Extracting Context 1 for {url}")
        ctx1 = extract_site_context(content, url, http_headers)
        
        # Phase 1.5: Persist Extraction
        try:
            upsert_extraction_data(url, ctx1.model_dump())
        except Exception as e:
            logger.error(f"Failed to persist extraction data for {url}: {e}")

        # Phase 2: Analysis Layer
        logger.info(f"Stage 2: Analyzing Context 2 for {url}")
        ctx2 = analyze_site_content(ctx1, url)
        
        # Phase 2.5: Persist Analysis
        try:
            upsert_analysis_data(url, ctx2.model_dump())
        except Exception as e:
            logger.error(f"Failed to persist analysis data for {url}: {e}")

        # Phase 3: Indexing Layer (Vector DB)
        logger.info(f"Stage 3: Indexing site content for {url}")
        chunk_count = index_site_content(ctx1, ctx2, chunk_size, chunk_overlap, name, url, task_id)

        return {"chunks_upserted": chunk_count}
