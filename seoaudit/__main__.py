"""Command line: python -m seoaudit https://example.com"""

import argparse
from pathlib import Path

from .checks import audit, rank
from .crawler import crawl
from .report import write_csv, write_html


def main() -> None:
    parser = argparse.ArgumentParser(prog="seoaudit", description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--max-pages", type=int, default=200)
    parser.add_argument("--delay", type=float, default=0.5, help="seconds between requests")
    parser.add_argument("--out", type=Path, default=Path("report"))
    args = parser.parse_args()

    site = crawl(args.url, args.max_pages, args.delay)
    issues = audit(site)
    args.out.mkdir(parents=True, exist_ok=True)
    write_csv(issues, args.out / "issues.csv")
    write_html(site, issues, args.out / "report.html")
    for row in rank(issues):
        print(f"{row['severity']:<7}{row['pages']:>4}  {row['check']}")
    print(f"\n{len(site.pages)} addresses checked. Report: {args.out / 'report.html'}")


if __name__ == "__main__":
    main()
