from pydantic import BaseModel, Field, HttpUrl


class IngestUrlsRequest(BaseModel):
    urls: list[HttpUrl] = Field(min_length=1)
    collection_name: str = "default"
    chunk_size: int = 900
    chunk_overlap: int = 150


class IngestCrawlRequest(BaseModel):
    seed_url: HttpUrl
    max_pages: int = Field(default=20, ge=1, le=200)
    max_depth: int = Field(default=2, ge=0, le=6)
    respect_robots: bool = True
    collection_name: str = "default"
    chunk_size: int = 900
    chunk_overlap: int = 150


class IngestResponse(BaseModel):
    pages_indexed: int
    chunks_upserted: int
    collection_name: str


class QueryRequest(BaseModel):
    question: str = Field(min_length=3)
    collection_name: str = "default"
    top_k: int = Field(default=4, ge=1, le=20)


class Citation(BaseModel):
    url: str
    title: str
    chunk_id: str


class QueryResponse(BaseModel):
    answer: str
    citations: list[Citation]


class HealthResponse(BaseModel):
    status: str
    environment: str
    default_collection: str
    vector_db_provider: str
    vector_db_base_url: str
    embedding_provider: str
    embedding_model: str
    llm_provider: str
    llm_model: str
    google_llm: str


class AnalyzeDocumentRequest(BaseModel):
    url: str
    name: str
    metadata: dict = {}
    chunk_size: int = 32768
    chunk_overlap: int = 1024
    propmt: str = ""


class JobStatus(BaseModel):
    job_id: str
    status: str
    meta: dict = {}
    result: dict | None = None


class Link(BaseModel):
    text: str
    href: str

class ExtractionContext(BaseModel):
    body_text: str
    raw_html: str
    links: list[str]
    script_text: str
    html_metadata: str
    http_headers: dict[str, str]
    dns_records: dict[str, list[str]]

class AnalysisContext(BaseModel):
    item_type: str = "unknown"
    schemas: list[dict] = []
    endpoints: list[str] = []
    technologies: list[str] = []
    ssl_provider: str = "unknown"
