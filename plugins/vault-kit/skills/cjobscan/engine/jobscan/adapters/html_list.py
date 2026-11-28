import html
import re
from datetime import date
from urllib.parse import urljoin

from jobscan.adapters import adapter, http
from jobscan.models import Job


@adapter("html_list")
def fetch(cfg: dict, today: date) -> list[Job]:
    """Plain careers page: every <a> whose href contains link_pattern is a job; title via title_regex on the tag."""
    page, jobs = http.get(cfg["url"]), {}
    for tag in re.findall(r"<a\s[^>]*>", page):
        href = re.search(r'href="([^"]+)"', tag)
        if not href or cfg["link_pattern"] not in href.group(1) or href.group(1).rstrip("/").endswith("careers"):
            continue
        url = urljoin(cfg["url"], html.unescape(href.group(1)))
        m = re.search(cfg["title_regex"], html.unescape(tag))
        title = m.group(1).strip() if m else url.rstrip("/").rsplit("/", 1)[-1].replace("-", " ").title()
        jobs.setdefault(url, Job(Job.make_id("html_list", url), title, cfg["org"],
                                 cfg.get("default_location", ""), url, "html_list", None, today))
    return list(jobs.values())
