import json
import os
from typing import TypedDict, List, Set, Optional

class TechSignature(TypedDict):
    name: str
    headers: Optional[dict[str, str]]  # header_name: substring
    html: Optional[List[str]]          # substrings in HTML
    scripts: Optional[List[str]]       # substrings in script text

def _load_signatures() -> List[TechSignature]:
    """Loads technology signatures from the local JSON file."""
    base_path = os.path.dirname(__file__)
    file_path = os.path.join(base_path, "tech_signatures.json")
    try:
        with open(file_path, "r") as f:
            return json.load(f)
    except Exception:
        return []

# Load signatures once at module level
TECH_SIGNATURES = _load_signatures()

def detect_technologies(http_headers: dict[str, str], html_content: str, script_text: str) -> list[str]:
    """
    A data-driven heuristic technology detector.
    Iterates through an external signature database to fingerprint technologies.
    """
    techs: Set[str] = set()
    
    headers_lower = {k.lower(): v.lower() for k, v in http_headers.items()}
    html_lower = html_content.lower()
    script_lower = script_text.lower()
    
    for sig in TECH_SIGNATURES:
        name = sig["name"]
        
        # Check Headers
        if sig.get("headers"):
            for h_name, h_val in sig["headers"].items():
                if h_name in headers_lower:
                    if not h_val or h_val in headers_lower[h_name]:
                        techs.add(name)
                        break
        
        # Check HTML
        if name not in techs and sig.get("html"):
            for pattern in sig["html"]:
                if pattern.lower() in html_lower:
                    techs.add(name)
                    break
        
        # Check Scripts
        if name not in techs and sig.get("scripts"):
            for pattern in sig["scripts"]:
                if pattern.lower() in script_lower:
                    techs.add(name)
                    break
                    
    return sorted(list(techs))
