from src.api.schemas import ExtractionContext
from src.core.ingestion.scraper import extract_text_content
from src.core.ingestion.dns_utils import get_dns_records

def extract_site_context(html_content: str, url: str, http_headers: dict = None) -> ExtractionContext:
    """
    Stage 1: Extraction Layer
    Takes raw HTML content and parses it into ExtractionContext mapping to Context Object #1.
    Delegates element parsing to the atoms scraper layer.
    """
    # Reuse existing atom functionality
    title, cleaned_text, script_text, header_metadata, links = extract_text_content(html_content)
    
    # Extract DNS records mapping
    dns_records = get_dns_records(url)
    
    return ExtractionContext(
        body_text=cleaned_text,
        raw_html=html_content,
        links=links,
        script_text=script_text,
        html_metadata=header_metadata,
        http_headers=http_headers or {}, 
        dns_records=dns_records
    )
