from typing import Any, Dict, Optional
from contextlib import contextmanager
from src._config.singletons.mongo_client import get_jobs_collection
from src.core.logging import logger

def create_job(job_id: str, status: str = "pending", meta: Optional[Dict[str, Any]] = None) -> None:
    coll = get_jobs_collection()
    doc = {
        "job_id": job_id,
        "status": status,
        "meta": meta or {},
        "result": None,
    }
    try:
        coll.insert_one(doc)
    except Exception:
        # fallback to upsert
        coll.update_one({"job_id": job_id}, {"$set": doc}, upsert=True)


def update_job(job_id: str, status: Optional[str] = None, result: Optional[Any] = None) -> None:
    coll = get_jobs_collection()
    update: Dict[str, Any] = {}
    if status is not None:
        update["status"] = status
    if result is not None:
        update["result"] = result
    if update:
        coll.update_one({"job_id": job_id}, {"$set": update}, upsert=True)


def get_job(job_id: str) -> Optional[Dict[str, Any]]:
    coll = get_jobs_collection()
    doc = coll.find_one({"job_id": job_id}, {"_id": 0})
    return doc

def list_jobs(limit: int = 100, skip: int = 0) -> list[Dict[str, Any]]:
    """Retrieves a list of all jobs with pagination."""
    coll = get_jobs_collection()
    return list(coll.find({}, {"_id": 0}).sort("_id", -1).skip(skip).limit(limit))

@contextmanager
def job_lifecycle(job_id: Optional[str], meta: Optional[Dict[str, Any]] = None):
    """
    Context manager to handle job state transitions.
    Ensures 'running' state on entry and 'failed' state on unhandled exception.
    The final 'completed' state should be set by the last stage of the pipeline
    to include specific business metrics, or defaulted here if not set.
    """
    if not job_id:
        yield
        return

    create_job(job_id, status="running", meta=meta)
    try:
        yield
    except Exception as exc:
        logger.error(f"Job {job_id} failed: {exc}")
        update_job(job_id, status="failed", result={"error": str(exc)})
        raise
