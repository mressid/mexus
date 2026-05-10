import ssl
import socket
from urllib.parse import urlparse
from src.core.logging import logger

def get_ssl_provider(url: str) -> str:
    """
    Safely opens a socket to the target URL's hostname to extract the SSL certificate issuer.
    Returns the organization name of the issuer, or 'Unknown' / error strings.
    """
    parsed = urlparse(url)
    hostname = parsed.hostname
    if not hostname:
        return "None"
    if parsed.scheme != "https":
        return "None (HTTP)"
        
    try:
        context = ssl.create_default_context()
        with socket.create_connection((hostname, 443), timeout=5) as sock:
            with context.wrap_socket(sock, server_hostname=hostname) as ssock:
                cert = ssock.getpeercert()
                if not cert:
                    return "Unknown"
                issuer = dict(x[0] for x in cert.get('issuer', []))
                return issuer.get('organizationName', 'Unknown Issuer')
    except Exception as e:
        logger.warning(f"Failed to extract SSL for {url}: {e}")
        return f"Error: {str(e)}"
