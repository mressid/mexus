from fastapi import APIRouter

from src.api.schemas import HealthResponse
from src.config import get_settings

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="ok",
        environment=settings.app_env,
        default_collection=settings.default_collection,
        vector_db_provider=settings.vector_db_provider,
        vector_db_base_url=settings.vector_db_base_url(),
        embedding_provider=settings.embedding_provider,
        embedding_model=settings.embedding_model,
        llm_provider=settings.llm_provider,
        llm_model=settings.llm_model,
        google_llm=settings.google_gemini_model_name
    )
