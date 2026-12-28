"""Write the result as a CSV file and as one HTML page."""

import csv
from html import escape
from pathlib import Path

from .checks import Issue, rank
from .crawler import Site

STYLE = """
:root{--ink:#17211d;--soft:#5b6963;--line:#dfe5e1;--paper:#fff;--wash:#f4f7f5;
--high:#a3271c;--medium:#8a5a00;--low:#3f5f77}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);
font:16px/1.5 Inter,system-ui,sans-serif}
main{max-width:1000px;margin:0 auto;padding:40px 24px 64px}
h1{font-size:30px;line-height:1.2;margin:0 0 6px;letter-spacing:-.01em}
h2{font-size:20px;margin:40px 0 12px}
p{margin:0 0 8px;max-width:68ch}.soft{color:var(--soft)}
.scroll{overflow-x:auto}
table{width:100%;border-collapse:collapse;font-size:15px}
th{font-weight:600;text-align:left;color:var(--soft);font-size:13px}
th,td{padding:9px 14px 9px 0;border-bottom:1px solid var(--line);vertical-align:top}
.n{text-align:right;font-variant-numeric:tabular-nums}
.high,.medium,.low{font-weight:600}
.high{color:var(--high)}.medium{color:var(--medium)}.low{color:var(--low)}
details{border-bottom:1px solid var(--line);padding:10px 0}
summary{cursor:pointer;font-weight:600}
li{margin:4px 0;overflow-wrap:anywhere}
"""


def write_csv(issues: list[Issue], path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["priority", "check", "severity", "page", "finding", "fix"])
        for position, row in enumerate(rank(issues), start=1):
            for issue in row["issues"]:
                writer.writerow([position, issue.check, issue.severity,
                                 issue.url, issue.detail, issue.fix])


def write_html(site: Site, issues: list[Issue], path: Path, note: str = "") -> None:
    rows = rank(issues)
    table = "".join(
        f"<tr><td class=n>{n}</td><td>{escape(r['check'])}</td>"
        f"<td class={r['severity']}>{r['severity'].capitalize()}</td>"
        f"<td class=n>{r['pages']}</td><td>{escape(r['fix'])}</td></tr>"
        for n, r in enumerate(rows, start=1)
    )
    details = "".join(
        f"<details><summary>{escape(r['check'])}</summary><ul>"
        + "".join(f"<li>{escape(i.url)}<br><span class=soft>{escape(i.detail)}</span></li>"
                  for i in r["issues"])
        + "</ul></details>"
        for r in rows
    )
    limit = ("<p>The crawl stopped at the page limit, so the list may be incomplete.</p>"
             if site.truncated else "")
    path.write_text(
        f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SEO audit of {escape(site.start)}</title><style>{STYLE}</style></head>
<body><main>
<h1>SEO audit</h1>
<p class="soft">{escape(site.start)}</p>
<p>{len(site.pages)} addresses checked, {len(issues)} findings in {len(rows)} groups.
Work from the top of the list down.</p>{limit}
<p class="soft">{escape(note)}</p>
<h2>What to fix first</h2>
<div class="scroll"><table><thead><tr><th class=n>#</th><th>Problem</th><th>Severity</th>
<th class=n>Pages</th><th>Fix</th></tr></thead><tbody>{table}</tbody></table></div>
<h2>Affected pages</h2>{details}
</main></body></html>
""", encoding="utf-8")
