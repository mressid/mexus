import re

def extract_endpoints_from_text(script_text: str) -> list[str]:
    """Basic regex heuristic to find API endpoints in extracted scripts."""
    endpoints = set()
    url_pattern = re.compile(r'https?://[^\s<>"\']+api[^\s<>"\']*')
    matches = url_pattern.findall(script_text)
    endpoints.update(matches)
    return list(endpoints)