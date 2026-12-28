# SEO site audit in Python

What should a website fix first to be found in search? This tool crawls a site, checks every page and puts the problems in order of priority.

![Audit report with a ranked list of problems](images/report.png)

## Try it

```bash
pip install -r requirements.txt
python example.py                          # audits the demo site
python -m seoaudit https://example.com     # audits a real site
pytest
```

The result is a report for people ([example](example_report/report.html)) and a CSV file for a spreadsheet ([example](example_report/issues.csv)).

**The demo site is invented.** It is a small bakery with 18 planted mistakes. The test checks that the audit finds all 18 and reports nothing else.

## What it checks

| Area | Checks |
| --- | --- |
| Can the page be found? | noindex, broken internal links, redirects, sitemap, robots.txt, pages without internal links, canonical address |
| Is the topic clear? | title, meta description, main heading, duplicates, little text |
| Is it usable? | alt text, mobile viewport, page language, structured data |

## How the ranking works

Each problem gets a severity: high (10), medium (3) or low (1). The score is the severity times the number of affected pages. The weights are my judgement, not numbers from Google, and they are easy to change in `seoaudit/checks.py`.

The same is true for the lengths. Google sets no fixed limit for titles or descriptions; 60 and 160 characters are common working values.

## Polite by default

The crawler follows robots.txt, stays on one host, waits half a second between pages and stops after 200 pages. Please audit only sites you own or have permission to check.

## Limits

- It reads the HTML that the server sends and does not run JavaScript
- It does not measure loading speed, backlinks or rankings
- It cannot judge whether a text is good

## About this project

This is a self-initiated sample project, not client work. It was made with the help of an AI assistant (Claude).
