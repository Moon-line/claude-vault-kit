import html
import re
from datetime import date

from jobscan.adapters import adapter, http
from jobscan.models import Job

_LINK = re.compile(r'href="(https://[^"]+/JobDetail/[^"]+)"[^>]*>\s*([^<]+?)\s*</a>', re.S)


@adapter("avature")
def fetch(cfg: dict, today: date) -> list[Job]:
    """Avature career site. Titles read 'City, Country | Title' for jobs abroad; no prefix means HQ (default_location)."""
    jobs, offset = {}, 0
    while True:
        page = http.get(f"{cfg['url']}?jobOffset={offset}")
        links = _LINK.findall(page)
        new = 0
        for url, raw in links:
            raw = html.unescape(raw)
            loc, title = raw.split(" | ", 1) if " | " in raw else (cfg.get("default_location", ""), raw)
            if url not in jobs:
                new += 1
                jobs[url] = Job(Job.make_id("avature", url), title.strip(), cfg["org"], loc.strip(), url,
                                "avature", None, today)
        if not new:
            return list(jobs.values())
        offset += len({url for url, _ in links})  # each job is linked twice (title + "Read more")
