from fastapi import FastAPI
import uvicorn

from src.api.routes_health import router as health_router
from src.api.routes_ingest import router as ingest_router
from src.api.routes_query import router as query_router
from src.api.routes_jobs import router as jobs_router
from src._config.config import get_settings
from src.core.logging.instance import setup_logging
setup_logging()

def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name)
    app.include_router(health_router)
    app.include_router(ingest_router)
    app.include_router(query_router)
    app.include_router(jobs_router)
    return app


app = create_app()


def run() -> None:
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=False)


if __name__ == "__main__":
    run()
