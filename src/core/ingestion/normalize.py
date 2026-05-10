import hashlib
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse


def canonicalize_url(url: str) -> str:
    parsed = urlparse(url.strip())
    scheme = parsed.scheme.lower() or "https"
    netloc = parsed.netloc.lower()
    if netloc.endswith(":80") and scheme == "http":
        netloc = netloc[:-3]
    if netloc.endswith(":443") and scheme == "https":
        netloc = netloc[:-4]

    path = parsed.path or "/"
    if path != "/" and path.endswith("/"):
        path = path[:-1]

    query = urlencode(sorted(parse_qsl(parsed.query, keep_blank_values=True)))
    return urlunparse((scheme, netloc, path, "", query, ""))


def is_same_domain(candidate_url: str, base_url: str) -> bool:
    candidate = urlparse(candidate_url)
    base = urlparse(base_url)
    return candidate.netloc.lower() == base.netloc.lower()


def make_document_id(url: str, content: str) -> str:
    payload = f"{canonicalize_url(url)}::{hash_text(content)}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def make_chunk_id(document_id: str, chunk_index: int, chunk_text: str) -> str:
    payload = f"{document_id}::{chunk_index}::{hash_text(chunk_text)}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def hash_text(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()
