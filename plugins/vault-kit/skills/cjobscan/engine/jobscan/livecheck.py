import re

from jobscan.adapters import http

_CLOSED = re.compile(r"no longer accepting|position has been filled|job not found|this job is closed|"
                     r"job (has )?expired|posting (has )?expired|no longer available", re.I)
_LISTING = re.compile(r"/(jobs|search|careers|SearchJobs|viewalljobs)/?(\?.*)?$", re.I)
MAX_TEXT = 8000
# HTML element classes that hold the job description (LinkedIn guest page, SAP SuccessFactors), so scorers get
# the JD, not menus. Tried on every page; first match wins.
_DESC_CLASSES = ("show-more-less-html__markup", "jobdescription")
# Text that follows the description on those pages; the JD is cut at the first one.
_TRAILER = re.compile(r"\b(Show more|Show less|Seniority level|Similar jobs|Share this job)\b", re.I)
_locations: dict[str, str] = {}


def _description(url: str, body: str) -> str:
    for cls in _DESC_CLASSES:
        m = re.search(rf'class="[^"]*\b{cls}\b[^"]*"[^>]*>', body)
        if m:
            return _TRAILER.split(http.text_of(body[m.end():]), 1)[0].strip()
    text = http.text_of(body)
    if "/JobDetail/" in url:  # Avature: "... Location\n Country-City ... Description\n <JD>"
        loc = re.search(r"\bLocation\s*\n\s*([^\n]+)", text)
        if loc:
            _locations[url] = loc.group(1).strip()
        _, sep, after = text.partition("Description\n")
        if sep:
            return after.strip()
    return text


def last_location(url: str) -> str | None:
    """Location field read from the job page during check(), when the site shows one (Avature)."""
    return _locations.get(url)


def check(url: str) -> tuple[bool, str]:
    """(still open?, job description text). Anything that stops us telling (bot blocks, 403/429, network or
    protocol errors) counts as open."""
    try:
        status, final, body = http.fetch(url)
        if status in (404, 410):
            return False, ""
        if status >= 400:
            return True, ""
        if _CLOSED.search(http.text_of(body)) or (final.rstrip("/") != url.rstrip("/") and _LISTING.search(final)):
            return False, ""
        return True, _description(url, body)[:MAX_TEXT]
    except Exception:  # one odd page must never sink a 30-minute run
        return True, ""


def is_live(url: str) -> bool:
    return check(url)[0]
