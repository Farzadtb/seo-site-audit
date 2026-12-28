"""The checks. Each one returns issues that name the page, the finding and the fix."""

from collections import defaultdict
from dataclasses import dataclass

from .crawler import Page, Site

# How much one affected page counts in the ranking. These weights are a
# judgement about urgency, not numbers published by a search engine.
WEIGHT = {"high": 10, "medium": 3, "low": 1}

# Common working limits. Google sets no fixed length for titles or descriptions.
TITLE_MAX = 60
DESCRIPTION_MAX = 160
THIN_WORDS = 100


@dataclass(frozen=True)
class Issue:
    check: str
    severity: str
    url: str
    detail: str
    fix: str


def _page_checks(page: Page) -> list[Issue]:
    issues = []

    def add(check, severity, detail, fix):
        issues.append(Issue(check, severity, page.url, detail, fix))

    if page.noindex:
        add("Page blocked from search", "high", "The page carries a noindex rule",
            "Remove noindex if the page should appear in search")
        return issues  # The other checks do not matter for a hidden page.

    if not page.title:
        add("Missing title", "high", "No <title> text",
            "Write a unique title that names the topic of the page")
    elif len(page.title) > TITLE_MAX:
        add("Long title", "low", f"{len(page.title)} characters",
            f"Put the main topic in the first {TITLE_MAX} characters")

    if not page.description:
        add("Missing meta description", "medium", "No description",
            "Summarise the page in one or two sentences")
    elif len(page.description) > DESCRIPTION_MAX:
        add("Long meta description", "low", f"{len(page.description)} characters",
            f"Shorten to about {DESCRIPTION_MAX} characters")

    if not any(page.h1):
        add("Missing main heading", "medium", "No <h1> text",
            "Add one heading that says what the page is about")
    elif len(page.h1) > 1:
        add("Several main headings", "low", f"{len(page.h1)} <h1> elements",
            "Keep one <h1> and turn the others into <h2>")

    if page.canonical and page.canonical != page.url:
        add("Canonical points elsewhere", "medium", f"Canonical is {page.canonical}",
            "Check that this is intended; otherwise point it to the page itself")
    if page.images_without_alt:
        add("Images without alt text", "medium", ", ".join(page.images_without_alt),
            'Describe the image, or use alt="" if it is decoration')
    if not page.viewport:
        add("No mobile viewport", "medium", "No viewport meta tag",
            "Add width=device-width, initial-scale=1")
    if page.words < THIN_WORDS:
        add("Little text", "low", f"{page.words} words",
            "Check whether the page answers the visitor's question")
    if not page.lang:
        add("No page language", "low", "No lang attribute on <html>",
            'Add the language, for example <html lang="en">')
    if not page.structured_data:
        add("No structured data", "low", "No JSON-LD found",
            "Add schema.org markup where a suitable type exists")
    return issues


def _duplicates(pages: list[Page], attribute: str, label: str) -> list[Issue]:
    groups = defaultdict(list)
    for page in pages:
        value = getattr(page, attribute)
        if value:
            groups[value.casefold()].append(page)
    return [
        Issue(f"Duplicate {label}", "medium", page.url,
              f"Shared by {len(group)} pages: {getattr(page, attribute)}",
              f"Give every page its own {label}")
        for group in groups.values() if len(group) > 1
        for page in group
    ]


def _link_checks(site: Site) -> list[Issue]:
    issues = []
    for page in site.pages.values():
        for link in sorted(page.links):
            target = site.pages.get(link)
            if target is None:
                continue
            if target.redirects_to:
                issues.append(Issue(
                    "Link to a redirect", "low", page.url,
                    f"{link} redirects to {target.redirects_to}",
                    "Link to the final address"))
            elif target.status == 0 or target.status >= 400:
                issues.append(Issue(
                    "Broken internal link", "high", page.url,
                    f"{link} answers {target.status or 'nothing'}",
                    "Correct the link, or redirect the old address"))
    return issues


def _sitemap_checks(site: Site, indexable: list[Page]) -> list[Issue]:
    if not site.sitemap:
        return [Issue("No sitemap", "medium", site.start, "No readable XML sitemap",
                      "Publish a sitemap and name it in robots.txt")]
    issues = []
    linked = {link for page in site.pages.values() for link in page.links}
    # A page that a linked address redirects to can be reached as well.
    linked |= {p.redirects_to for p in site.pages.values()
               if p.redirects_to and p.url in linked}
    for page in indexable:
        if page.url not in site.sitemap:
            issues.append(Issue("Not in the sitemap", "low", page.url,
                                "Page found by links only", "Add it to the sitemap"))
        # A truncated crawl has not seen every link, so it cannot prove this.
        if page.url not in linked and page.url != site.start and not site.truncated:
            issues.append(Issue("No internal links to the page", "medium", page.url,
                                "Found only in the sitemap",
                                "Link to it from a related page"))
    return issues


def audit(site: Site) -> list[Issue]:
    """Run every check on a crawled site."""
    content = [p for p in site.pages.values() if p.is_html]
    indexable = [p for p in content if not p.noindex]
    issues = [issue for page in content for issue in _page_checks(page)]
    issues += _duplicates(indexable, "title", "title")
    issues += _duplicates(indexable, "description", "meta description")
    issues += _link_checks(site)
    issues += _sitemap_checks(site, indexable)
    if not site.has_robots:
        issues.append(Issue("No robots.txt", "low", site.start, "File not found",
                            "Add robots.txt with the address of the sitemap"))
    return issues


def rank(issues: list[Issue]) -> list[dict]:
    """Group issues by check. Highest score first: weight times affected pages."""
    groups = defaultdict(list)
    for issue in issues:
        groups[issue.check].append(issue)
    rows = [
        {
            "check": check,
            "severity": group[0].severity,
            "pages": len({i.url for i in group}),
            "score": WEIGHT[group[0].severity] * len({i.url for i in group}),
            "fix": group[0].fix,
            "issues": group,
        }
        for check, group in groups.items()
    ]
    return sorted(rows, key=lambda r: (-r["score"], -WEIGHT[r["severity"]], r["check"]))
