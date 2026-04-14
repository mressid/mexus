

import hashlib

from langchain_core.documents import Document

from src.agents.scraping_analyser.scraping_analyzer_agent import get_analyzer_agent
from src.config import Settings, get_settings
from src.rag.chunking import split_documents
from src.singletons.celery_instance import app
import random
import time

@app.task(name='analyse_document')
def analyse_documents(content: str, chunk_size: int, chunk_overlap: int, name: str, url: str):
    payload = f"manual::{1}::{content}".encode("utf-8")
    settings = get_settings()
    doc = Document(
        page_content=content,
        metadata={
            "chunk_id": hashlib.sha256(payload).hexdigest(),
            "title": name,
            "url": url,
            "source": "analyze",
            "chunk_index": 1,
            "embedding_model": settings.embedding_model,
            "embedding_model_provider": settings.embedding_provider
            },
    )

    chunks = split_documents([doc], chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    analyzer = get_analyzer_agent(settings)
    response_each_chunk = []
    for chunk in chunks:
        time.sleep(1 + random.randint(5, 10) * 0.1)
        response = analyzer.invoke({
            "messages" : [
            {
                "role": "user",
                "content": f"Document chunk context: {chunk}"
            },
            {
                "role": "user",
                "content": "can you find an job elememt in the document ?"
            },
        ]})
        response_each_chunk.append(response)
