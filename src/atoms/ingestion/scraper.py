from dataclasses import dataclass

import httpx
from bs4 import BeautifulSoup
from langchain_core.documents import Document

from src._config.config import Settings
from src.atoms.ingestion.normalize import canonicalize_url, make_document_id
from src.atoms.alogging import logger


@dataclass
class ScrapedPage:
    url: str
    title: str
    text: str
    html: str
    script_text: str = ""
    header_metadata: str = ""
    links: list[str] = None
    http_headers: dict = None

    metadata: dict = None


def fetch_page(url: str, settings: Settings) -> ScrapedPage:
    logger.info(f"Fetching URL: {url}")
    headers = {"User-Agent": settings.user_agent}
    timeout = httpx.Timeout(settings.request_timeout_seconds)

    with httpx.Client(follow_redirects=True, headers=headers, timeout=timeout) as client:
        response = client.get(url)
        response.raise_for_status()

    html = response.text
    response.headers
    # Extract content and metadata
    title, text, script_text, header_metadata, links = extract_text_content(html)
    http_headers_dict = dict(response.headers)
    return ScrapedPage(url=canonicalize_url(str(response.url)), title=title, text=text, html=html, script_text=script_text, links=links, metadata={"header": header_metadata}, header_metadata=header_metadata, http_headers=http_headers_dict)

"""
Context Object #1
Contains
- Body Text
- LINKS A tag
- Script Text
- Html Header Metadata
- HTTP Header
"""
"""
Breaking Changes
"""
def extract_text_content(html: str) -> tuple[str, str]:
    
    """
        returns title, cleaned_text, script_text, header_metadata, links
    """
    soup = BeautifulSoup(html, "html.parser")

    for tag in soup(["style", "noscript", "svg", "iframe", "symbol", "footer"]):
        tag.decompose()

    title_tag = soup.find("title")
    title = title_tag.get_text(strip=True) if title_tag else "Untitled"

    body = soup.find("body") or soup
    
    # Extract JS text
    scripts = soup.find_all("script")
    script_text = "\n".join(script.get_text(separator="\n", strip=True) for script in scripts)
    
    # Header Extraction
    header = soup.find("head")
    header_metadata = header.get_text(separator="\n", strip=True) if header else ""

    # links Extraction
    links = [a.get("href") for a in soup.find_all("a", href=True)]

    raw_text = body.get_text(separator="\n", strip=True)
    cleaned_lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
    cleaned_text = "\n".join(cleaned_lines)

    
    return title, cleaned_text, script_text, header_metadata, links

def extract_text_content_changed(html: str) -> tuple[str, str]:
    soup = BeautifulSoup(html, "html.parser")

    for tag in soup(["style", "noscript", "svg", "iframe", "nav", "footer"]):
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
