"""Build the demo website: an invented bakery with planted SEO mistakes."""

from pathlib import Path

ROOT = Path(__file__).parent / "demo_site"
FILLER = ("This text belongs to an invented bakery that exists only to test the audit. "
          "It describes bread, dough, flour and opening hours in ordinary sentences. ") * 6
NAV = '<nav><a href="/">Home</a> <a href="/bread.html">Bread</a> <a href="/cakes.html">Cakes</a> <a href="/contact.html">Contact</a></nav>'
SCHEMA = '<script type="application/ld+json">{"@context":"https://schema.org","@type":"Bakery","name":"Demo Bakery"}</script>'


def page(title="", description="", h1=("",), body="", head="", lang=' lang="en"',
         viewport=True, schema=True, text=FILLER):
    parts = ['<!DOCTYPE html>', f"<html{lang}><head><meta charset='utf-8'>"]
    if title:
        parts.append(f"<title>{title}</title>")
    if description:
        parts.append(f'<meta name="description" content="{description}">')
    if viewport:
        parts.append('<meta name="viewport" content="width=device-width, initial-scale=1">')
    parts += [SCHEMA if schema else "", head, "</head><body>", NAV]
    parts += [f"<h1>{h}</h1>" for h in h1 if h]
    parts += [f"<p>{text}</p>", body, "</body></html>"]
    return "\n".join(p for p in parts if p) + "\n"


PAGES = {
    "index.html": page(
        "Demo Bakery: sourdough and cakes", "An invented bakery used to test an SEO audit.",
        ["Demo Bakery"],
        '<a href="/opening-hours.html">Opening hours</a> <a href="/old-shop.html">Shop</a>'),
    # Planted: broken link to opening-hours.html, link to a redirect (old-shop.html).
    "bread.html": page(
        "Our products | Demo Bakery", "Sourdough, rye and wheat bread from the demo bakery.",
        ["Bread"], '<img src="/rye.jpg"> <img src="/line.svg" alt="">'),
    # Planted: title shared with cakes.html, one image without alt text.
    "cakes.html": page(
        "Our products | Demo Bakery", "", ["Cakes", "Birthday cakes"],
        '<a href="/wedding-cakes.html">Wedding cakes</a>'),
    # Planted: no description, two main headings.
    "wedding-cakes.html": page(
        "Wedding cakes", "Wedding cakes from the demo bakery, made to order.",
        ["Wedding cakes"], head='<meta name="robots" content="noindex">'),
    # Planted: a sales page hidden from search.
    "contact.html": page(
        "", "How to reach the demo bakery.", [], schema=False, lang="", viewport=False,
        text="Write to us."),
    # Planted: no title, heading, language, viewport or schema, and little text.
    "shop.html": page(
        "Shop", "Order bread from the demo bakery.", ["Shop"],
        head='<link rel="canonical" href="/">'),
    # Planted: the canonical points to the home page.
    "catering.html": page(
        "Catering for offices, weddings, birthdays and every other event in town",
        "Catering from the demo bakery.", ["Catering"]),
    # Planted: long title, and no page links here.
}


def build(base: str = "http://127.0.0.1:8000", root: Path = ROOT) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    for name, html in PAGES.items():
        (root / name).write_text(html, encoding="utf-8")
    listed = ["", "bread.html", "cakes.html", "contact.html", "catering.html"]
    entries = "".join(f"<url><loc>{base}/{name}</loc></url>" for name in listed)
    (root / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{entries}</urlset>\n',
        encoding="utf-8")
    (root / "robots.txt").write_text(
        f"User-agent: *\nDisallow: /private/\nSitemap: {base}/sitemap.xml\n", encoding="utf-8")
    return root
