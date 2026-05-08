from fastapi import APIRouter, HTTPException

from src.api.schemas import Citation, QueryRequest, QueryResponse
from src._config.config import get_settings
from src.atoms.rag.generator import generate_answer
from src.atoms.rag.retriever import retrieve_documents

router = APIRouter(prefix="/query", tags=["query"])


@router.post("", response_model=QueryResponse)
def query(payload: QueryRequest) -> QueryResponse:
    settings = get_settings()

    try:
        docs = retrieve_documents(
            question=payload.question,
            settings=settings,
            collection_name=payload.collection_name,
            top_k=payload.top_k,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve context: {exc}") from exc

    if not docs:
        return QueryResponse(answer="No relevant context found in the selected collection.", citations=[])

    try:
        answer = generate_answer(payload.question, docs, settings)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to generate answer: {exc}") from exc

    citations = [
        Citation(
            url=doc.metadata.get("url", "unknown"),
            title=doc.metadata.get("title", "untitled"),
            chunk_id=doc.metadata.get("chunk_id", ""),
        )
        for doc in docs
    ]
    return QueryResponse(answer=answer, citations=citations)
