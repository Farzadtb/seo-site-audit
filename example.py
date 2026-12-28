"""Audit the demo website and write the report to example_report/."""

from pathlib import Path

from demo_server import demo_site
from seoaudit.checks import audit, rank
from seoaudit.crawler import crawl
from seoaudit.report import write_csv, write_html

OUT = Path(__file__).parent / "example_report"

with demo_site(port=8000) as base:
    site = crawl(base, delay=0)

issues = audit(site)
OUT.mkdir(exist_ok=True)
write_csv(issues, OUT / "issues.csv")
write_html(site, issues, OUT / "report.html",
           note="Demo: the audited website is invented and its mistakes were planted.")
for row in rank(issues):
    print(f"{row['severity']:<7}{row['pages']:>3}  {row['check']}")
print(f"\n{len(site.pages)} addresses, {len(issues)} findings")
