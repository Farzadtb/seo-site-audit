import pytest

from demo_server import demo_site
from seoaudit.checks import Issue, audit, rank
from seoaudit.crawler import Page, Site, crawl, normalise, parse_page


@pytest.fixture(scope="module")
def found(tmp_path_factory):
    with demo_site(root=tmp_path_factory.mktemp("site")) as base:
        site = crawl(base, delay=0)
    return {(i.check, i.url.removeprefix(base)) for i in audit(site)}


def test_finds_every_planted_mistake_and_nothing_else(found):
    assert found == {
        ("Broken internal link", "/"),
        ("Link to a redirect", "/"),
        ("Duplicate title", "/bread.html"),
        ("Duplicate title", "/cakes.html"),
        ("Images without alt text", "/bread.html"),
        ("Missing meta description", "/cakes.html"),
        ("Several main headings", "/cakes.html"),
        ("Page blocked from search", "/wedding-cakes.html"),
        ("Missing title", "/contact.html"),
        ("Missing main heading", "/contact.html"),
        ("No page language", "/contact.html"),
        ("No mobile viewport", "/contact.html"),
        ("No structured data", "/contact.html"),
        ("Little text", "/contact.html"),
        ("Canonical points elsewhere", "/shop.html"),
        ("Not in the sitemap", "/shop.html"),
        ("Long title", "/catering.html"),
        ("No internal links to the page", "/catering.html"),
    }


def test_crawl_respects_robots_and_page_limit(tmp_path):
    with demo_site(root=tmp_path) as base:
        limited = crawl(base, max_pages=2, delay=0)
        (tmp_path / "index.html").write_text('<a href="/private/a.html">x</a>')
        full = crawl(base, delay=0)
    assert len(limited.pages) == 2 and limited.truncated
    assert f"{base}/private/a.html" in full.blocked
    assert f"{base}/private/a.html" not in full.pages


def test_decorative_image_is_not_reported():
    page = parse_page("https://a.test/", 200, '<img src="a" alt=""><img src="b">')
    assert page.images_without_alt == ["b"]


def test_noindex_in_http_header():
    assert parse_page("https://a.test/", 200, "<p>x</p>", "noindex").noindex


def test_links_are_resolved_and_filtered():
    html = '<a href="b#part">b</a><a href="mailto:x@a.test">m</a>'
    assert parse_page("https://a.test/dir/a", 200, html).links == {"https://a.test/dir/b"}
    assert normalise("https://a.test") == "https://a.test/"


def test_rank_puts_severity_times_pages_first():
    low = [Issue("Low", "low", f"/{n}", "", "") for n in range(4)]
    high = [Issue("High", "high", "/", "", "")]
    twice = [Issue("Medium", "medium", "/", "a", ""), Issue("Medium", "medium", "/", "b", "")]
    assert [(r["check"], r["score"]) for r in rank(low + high + twice)] == [
        ("High", 10), ("Low", 4), ("Medium", 3)]


def test_missing_sitemap_and_robots():
    page = Page("https://a.test/", 200, is_html=True)
    site = Site(page.url, {page.url: page}, set(), False, set())
    checks = {i.check for i in audit(site)}
    assert {"No sitemap", "No robots.txt"} <= checks
