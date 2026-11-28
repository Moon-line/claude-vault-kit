import html
import re
from datetime import date

from jobscan.adapters import adapter, http
from jobscan.dates import parse_posted
from jobscan.models import Job

_CARD = re.compile(r'<div class="card [^"]*j-(\w+)"(.*?)View More', re.S)


@adapter("jobvite_cards")
def fetch(cfg: dict, today: date) -> list[Job]:
    """Vacancies page of cards that link to Jobvite job pages."""
    jobs = {}
    for jid, card in _CARD.findall(http.get(cfg["url"])):
        url = f"https://app.jobvite.com/CompanyJobs/Job.aspx?j={jid}"
        h6 = [html.unescape(x).strip() for x in re.findall(r"<h6[^>]*>([^<]*)</h6>", card)]
        title = re.search(r"<h4[^>]*>([^<]+)</h4>", card)
        dt = re.search(r'class="vac-date[^"]*"><span>([^<]+)', card)
        desc = re.search(r"<p[^>]*>(.*?)</p>", card, re.S)
        if title and url not in jobs:
            jobs[url] = Job(Job.make_id("jobvite", url), html.unescape(title.group(1)).strip(), cfg["org"],
                            h6[-1] if h6 else "", url, "jobvite", parse_posted(dt.group(1) if dt else None, today),
                            today, http.text_of(desc.group(1)) if desc else "")
    return list(jobs.values())
