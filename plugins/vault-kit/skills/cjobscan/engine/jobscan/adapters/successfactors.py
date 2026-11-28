import html
import re
from datetime import date

from jobscan.adapters import adapter, http
from jobscan.dates import parse_posted
from jobscan.models import Job

_ROW = re.compile(r'<tr class="data-row">(.*?)</tr>', re.S)


@adapter("successfactors")
def fetch(cfg: dict, today: date) -> list[Job]:
    """SAP SuccessFactors career site: /search/ results table, 25 rows per page."""
    base, jobs, start = cfg["url"].rstrip("/"), {}, 0
    while True:
        page = http.get(f"{base}/search/?q=&sortColumn=referencedate&sortDirection=desc&startrow={start}")
        rows = _ROW.findall(page)
        new = 0
        for row in rows:
            m = re.search(r'href="(/job/[^"]+)"[^>]*class="jobTitle-link"[^>]*>([^<]+)', row) or \
                re.search(r'class="jobTitle-link"[^>]*href="(/job/[^"]+)"[^>]*>([^<]+)', row)
            if not m:
                continue
            url = base + html.unescape(m.group(1))
            loc = re.search(r'class="jobLocation"[^>]*>\s*<span[^>]*>([^<]+)', row) or \
                re.search(r'class="jobLocation"[^>]*>\s*([^<]+)', row)
            dt = re.search(r'class="jobDate"[^>]*>\s*([^<]+)', row)
            if url not in jobs:
                new += 1
                jobs[url] = Job(Job.make_id("successfactors", url), html.unescape(m.group(2)).strip(), cfg["org"],
                                (loc.group(1).strip() if loc else "") or cfg.get("default_location", ""), url, "successfactors",
                                parse_posted(dt.group(1) if dt else None, today), today)
        if not rows or not new:
            return list(jobs.values())
        start += len(rows)
