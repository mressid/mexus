from fastapi import APIRouter, HTTPException

from src.api.schemas import JobStatus
from src.core.persistence.job import get_job, list_jobs

router = APIRouter(prefix="/jobs", tags=["jobs"])

@router.get("", response_model=list[JobStatus])
def get_all_jobs(limit: int = 100, skip: int = 0):
    """Retrieves a list of all background jobs."""
    return list_jobs(limit=limit, skip=skip)

@router.get("/{job_id}", response_model=JobStatus)
def get_job_status(job_id: str):
    job = get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job
