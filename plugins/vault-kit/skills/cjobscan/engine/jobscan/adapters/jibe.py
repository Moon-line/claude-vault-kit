import json
from datetime import date

from jobscan.adapters import adapter, http
from jobscan.dates import parse_posted
from jobscan.models import Job


@adapter("jibe")
def fetch(cfg: dict, today: date) -> list[Job]:
    """iCIMS/Jibe career portal JSON API (/api/jobs), 10 per page."""
    base, jobs, page = cfg["url"].rstrip("/"), [], 1
    while True:
        data = json.loads(http.get(f"{base}/api/jobs?page={page}&sortBy=posted_date&descending=true&internal=false"))
        batch = data.get("jobs") or []
        for item in batch:
            d = item["data"]
            url = f"{base}/jobs/{d['slug']}"
            jobs.append(Job(Job.make_id("jibe", url), d["title"].strip(), cfg["org"],
                            d.get("full_location") or d.get("country") or "", url, "jibe",
                            parse_posted(d.get("posted_date"), today), today,
                            http.text_of(d.get("description") or "")))
        if not batch or len(jobs) >= data.get("totalCount", 0):
            return jobs
        page += 1
