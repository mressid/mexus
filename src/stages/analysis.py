from src.api.schemas import ExtractionContext, AnalysisContext
from src.core.agents.scraping_analyser.scraping_analyzer_agent import extract_schema_from_context
from src.core.ingestion.heuristics import extract_endpoints_from_text
from src.core.ingestion.technologies import detect_technologies
from src.core.ingestion.ssl_utils import get_ssl_provider
from src._config.config import get_settings

def analyze_site_content(ctx1: ExtractionContext, url: str) -> AnalysisContext:
    """
    Stage 2: Analysis Layer
    Takes ExtractionContext and runs the LLM / heuristics to produce AnalysisContext.
    Delegates all actual intelligence logic to underlying atoms.
    """
    settings = get_settings()
    
    # 1. Use analyzer atom with HTML context to find deep structured schemas
    # We pass both the raw HTML (for selectors) and cleaned text (for semantic context)
    analysis_result = extract_schema_from_context(ctx1.raw_html, ctx1.body_text, settings)
    
    item_type = analysis_result.get("item_type", "unknown")
    schemas = [analysis_result.get("schema", {})] if "schema" in analysis_result else []
        
    # 2. Use heuristic atom to extract endpoints
    endpoints = extract_endpoints_from_text(ctx1.script_text)
    
    # 3. Detect technologies
    technologies = detect_technologies(ctx1.http_headers, ctx1.body_text, ctx1.script_text)
    
    # 4. Detect SSL provider
    ssl_provider = get_ssl_provider(url)
    
    return AnalysisContext(
        item_type=item_type,
        schemas=schemas,
        endpoints=endpoints,
        technologies=technologies,
        ssl_provider=ssl_provider
    )
