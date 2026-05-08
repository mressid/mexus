from langchain_core.documents import Document
from langchain_core.messages import HumanMessage, SystemMessage

from src._config.config import Settings
from src.atoms.rag.providers import get_llm_provider


SYSTEM_PROMPT = (
    "You are a RAG assistant. Use only the provided context to answer. "
    "If the context is insufficient, say so explicitly."
)


def build_context(docs: list[Document]) -> str:
    parts: list[str] = []
    for idx, doc in enumerate(docs, start=1):
        url = doc.metadata.get("url", "unknown")
        title = doc.metadata.get("title", "untitled")
        parts.append(f"[Source {idx}] {title} ({url})\n{doc.page_content}")
    return "\n\n".join(parts)


def generate_answer(question: str, docs: list[Document], settings: Settings) -> str:
    provider = get_llm_provider(settings.llm_provider)
    llm = provider.build(settings)

    context = build_context(docs)
    user_prompt = (
        f"Question:\n{question}\n\n"
        f"Context:\n{context}\n\n"
        "Return a concise answer and do not invent facts."
    )
    response = llm.invoke([
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=user_prompt),
    ])
    return response.content if isinstance(response.content, str) else str(response.content)
