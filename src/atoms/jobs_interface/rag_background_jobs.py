

import hashlib

from bs4 import BeautifulSoup
from langchain_core.documents import Document
from langchain.messages import AIMessage

from src.atoms.agents.scraping_analyser.scraping_analyzer_agent import get_analyzer_agent
from src._config.config import get_settings
from src.atoms.rag.chunking import split_documents
from src._config.singletons.celery_instance import app
import random
import time
from src.atoms.alogging import logger
import re

@app.task(
    name='analyse_document',
    retry_backoff=True,
    retry_kwargs={"max_retries": 3}
)
def analyse_documents(content: str, chunk_size: int, chunk_overlap: int, name: str, url: str):
    soup = BeautifulSoup(content, "lxml")
    body = soup.body
    # remove svgs
    for svg_tag in body.find_all("svg"):
        svg_tag.decompose()

    for script_tag in body.find_all("script"):
        script_tag.decompose()

    cleaned_content = str(body)
    print("Cleared text is", cleaned_content)
    payload = f"manual::{1}::{cleaned_content}".encode("utf-8")
    settings = get_settings()
    doc = Document(
        page_content=cleaned_content,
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
    
    chunks = split_documents([doc], chunk_size=2**17, chunk_overlap=chunk_overlap) # 65,536
    analyzer = get_analyzer_agent(settings)
    response_each_chunk = []
    for chunk in chunks:
        time.sleep(random.randint(20, 30)) # being nice to server
        response = analyzer.invoke({
            "messages" : [
            {
                "role": "user",
                "content": f"Document chunk context: {chunk}"
            },
            {
                "role": "user",
                "content": "can you find an element like post, product, job ... ?"
            },
        ]})
        messages = response.get('messages')
        if messages is None:
            logger.error("API Level Error: Can't get messages instance")
            raise RuntimeError("API Level Error: Can't get messages instance")
        ai_responses = list(filter(lambda mes: isinstance(mes, AIMessage), messages))
        print(ai_responses)
        response_each_chunk.append(response)
