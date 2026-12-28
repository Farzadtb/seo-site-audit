"""Small, polite crawler for one website."""

import time
import xml.etree.ElementTree as ET
from collections import deque
from dataclasses import dataclass, field
from urllib.parse import urldefrag, urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

USER_AGENT = "seo-site-audit/1.0"


@dataclass
class Page:
    """What the crawler learned about one address."""

    url: str
    status: int
    redirects_to: str = ""
    title: str = ""
    description: str = ""
    h1: list[str] = field(default_factory=list)
    canonical: str = ""
    noindex: bool = False
    lang: str = ""
    viewport: bool = False
    structured_data: bool = False
    words: int = 0
    images_without_alt: list[str] = field(default_factory=list)
    links: set[str] = field(default_factory=set)
    is_html: bool = False


@dataclass
class Site:
    """All crawled pages, plus the addresses listed in the sitemap."""

    start: str
    pages: dict[str, Page]
    sitemap: set[str]
    has_robots: bool
    blocked: set[str]
    truncated: bool = False


def normalise(url: str) -> str:
    """Drop the fragment and give a bare domain its slash."""
    url = urldefrag(url).url
    return url + "/" if urlsplit(url).path == "" else url


def parse_page(url: str, status: int, html: str, robots_header: str = "") -> Page:
    """Read the SEO-relevant parts of one HTML page."""
    soup = BeautifulSoup(html, "html.parser")
    page = Page(url=url, status=status, is_html=True)

    def meta(name: str) -> str:
        tag = soup.find("meta", attrs={"name": lambda v: v and v.lower() == name})
        return (tag.get("content") or "").strip() if tag else ""

    if soup.title:
        page.title = soup.title.get_text(" ", strip=True)
    page.description = meta("description")
    page.h1 = [h.get_text(" ", strip=True) for h in soup.find_all("h1")]
    page.noindex = "noindex" in f"{meta('robots')} {robots_header}".lower()
    page.lang = (soup.html.get("lang") or "") if soup.html else ""
    page.viewport = bool(meta("viewport"))
    page.structured_data = bool(soup.find("script", type="application/ld+json"))

    canonical = soup.find("link", rel="canonical")
    if canonical and canonical.get("href"):
        page.canonical = normalise(urljoin(url, canonical["href"]))

    # alt="" is correct for decorative images, so only a missing alt counts.
    page.images_without_alt = [
        img.get("src", "") for img in soup.find_all("img") if img.get("alt") is None
    ]
    for a in soup.find_all("a", href=True):
        link = normalise(urljoin(url, a["href"].strip()))
        if urlsplit(link).scheme in ("http", "https"):
            page.links.add(link)

    for tag in soup(["script", "style", "noscript", "template"]):
        tag.decompose()
    page.words = len(soup.body.get_text(" ").split()) if soup.body else 0
    return page


def read_sitemap(session: requests.Session, url: str, depth: int = 0) -> set[str]:
    """Addresses in a sitemap, following sitemap index files."""
    try:
        response = session.get(url, timeout=15)
        root = ET.fromstring(response.content) if response.ok else None
    except (requests.RequestException, ET.ParseError):
        return set()
    if root is None:
        return set()
    addresses = {e.text.strip() for e in root.iter() if e.tag.endswith("}loc") and e.text}
    if root.tag.endswith("sitemapindex"):
        if depth >= 2:
            return set()
        return set().union(*(read_sitemap(session, a, depth + 1) for a in addresses))
    return {normalise(a) for a in addresses}


def crawl(start: str, max_pages: int = 200, delay: float = 0.5) -> Site:
    """Visit the pages of one host, starting at `start` and at its sitemap."""
    start = normalise(start)
    host = urlsplit(start).netloc
    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT

    robots = RobotFileParser()
    try:
        response = session.get(urljoin(start, "/robots.txt"), timeout=15)
        has_robots = response.ok
        robots.parse(response.text.splitlines() if has_robots else [])
    except requests.RequestException:
        has_robots = False
        robots.parse([])

    sitemap: set[str] = set()
    for address in robots.site_maps() or [urljoin(start, "/sitemap.xml")]:
        sitemap |= read_sitemap(session, address)

    queue = deque([start, *sorted(a for a in sitemap if urlsplit(a).netloc == host)])
    seen = set(queue)
    pages: dict[str, Page] = {}
    blocked: set[str] = set()

    while queue and len(pages) < max_pages:
        url = queue.popleft()
        if not robots.can_fetch(USER_AGENT, url):
            blocked.add(url)
            continue
        try:
            response = session.get(url, timeout=15, allow_redirects=False)
        except requests.RequestException:
            pages[url] = Page(url=url, status=0)
            continue

        if response.is_redirect:
            target = normalise(urljoin(url, response.headers["Location"]))
            page = Page(url=url, status=response.status_code, redirects_to=target)
            found = {target}
        elif "html" in response.headers.get("Content-Type", "") and response.ok:
            if "charset" not in response.headers.get("Content-Type", "").lower():
                response.encoding = response.apparent_encoding
            page = parse_page(
                url, response.status_code, response.text,
                response.headers.get("X-Robots-Tag", ""),
            )
            found = page.links
        else:
            page = Page(url=url, status=response.status_code)
            found = set()

        pages[url] = page
        for link in sorted(found):
            if urlsplit(link).netloc == host and link not in seen:
                seen.add(link)
                queue.append(link)
        time.sleep(delay)

    return Site(start, pages, sitemap, has_robots, blocked, truncated=bool(queue))
