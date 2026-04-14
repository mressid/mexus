from dataclasses import dataclass

import httpx
from bs4 import BeautifulSoup
from langchain_core.documents import Document

from src.config import Settings
from src.ingestion.normalize import canonicalize_url, make_document_id


@dataclass
class ScrapedPage:
    url: str
    title: str
    text: str
    html: str


def fetch_page(url: str, settings: Settings) -> ScrapedPage:
    headers = {"User-Agent": settings.user_agent}
    timeout = httpx.Timeout(settings.request_timeout_seconds)

    with httpx.Client(follow_redirects=True, headers=headers, timeout=timeout) as client:
        response = client.get(url)
        response.raise_for_status()

    html = response.text
    title, text = extract_text_content(html)
    return ScrapedPage(url=canonicalize_url(str(response.url)), title=title, text=text, html=html)


def extract_text_content(html: str) -> tuple[str, str]:
    soup = BeautifulSoup(html, "html.parser")

    for tag in soup(["script", "style", "noscript", "svg", "iframe", "nav", "footer"]):
        tag.decompose()

    title_tag = soup.find("title")
    title = title_tag.get_text(strip=True) if title_tag else "Untitled"

    body = soup.find("body") or soup
    raw_text = body.get_text(separator="\n", strip=True)
    cleaned_lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
    cleaned_text = "\n".join(cleaned_lines)

    return title, cleaned_text


def page_to_document(page: ScrapedPage, crawl_depth: int = 0) -> Document:
    document_id = make_document_id(page.url, page.text)
    metadata = {
        "document_id": document_id,
        "url": page.url,
        "title": page.title,
        "crawl_depth": crawl_depth,
        "source_type": "web",
    }
    return Document(page_content=page.text, metadata=metadata)
