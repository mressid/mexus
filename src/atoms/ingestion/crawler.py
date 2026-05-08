import time
from collections import deque
from urllib import robotparser
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from src._config.config import Settings
from src.atoms.ingestion.normalize import canonicalize_url, is_same_domain
from src.atoms.ingestion.scraper import ScrapedPage, fetch_page


def crawl_domain(
    seed_url: str,
    settings: Settings,
    max_pages: int = 20,
    max_depth: int = 2,
    respect_robots: bool = True,
) -> list[tuple[ScrapedPage, int]]:
    seed = canonicalize_url(seed_url)
    queue: deque[tuple[str, int]] = deque([(seed, 0)])
    seen: set[str] = set()
    pages: list[tuple[ScrapedPage, int]] = []

    robots = robotparser.RobotFileParser()
    if respect_robots:
        robots_url = urljoin(seed, "/robots.txt")
        robots.set_url(robots_url)
        try:
            robots.read()
        except Exception:
            respect_robots = False

    while queue and len(pages) < max_pages:
        url, depth = queue.popleft()
        if depth > max_depth or url in seen:
            continue
        seen.add(url)

        if respect_robots and not robots.can_fetch(settings.user_agent, url):
            continue

        try:
            page = fetch_page(url, settings)
        except Exception:
            continue

        pages.append((page, depth))

        if depth >= max_depth:
            continue

        links = extract_links(page.html, page.url)
        for link in links:
            normalized = canonicalize_url(link)
            if normalized in seen:
                continue
            if not is_same_domain(normalized, seed):
                continue
            queue.append((normalized, depth + 1))

        if settings.crawl_delay_seconds > 0:
            time.sleep(settings.crawl_delay_seconds)

    return pages


def extract_links(html: str, page_url: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    links: list[str] = []
    for anchor in soup.find_all("a", href=True):
        candidate = urljoin(page_url, anchor.get("href", "").strip())
        if candidate.startswith("http://") or candidate.startswith("https://"):
            links.append(candidate)
    return links
