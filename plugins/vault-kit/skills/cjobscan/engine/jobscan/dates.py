import re
from datetime import date, datetime, timedelta

_UNITS = {"day": 1, "week": 7, "month": 30}


def parse_posted(text: str | None, today: date) -> date | None:
    """Posted-date text from any source -> date, or None when unreadable."""
    if not text:
        return None
    s = text.strip().lower()
    if "today" in s or "just now" in s or "hour" in s:
        return today
    if "yesterday" in s:
        return today - timedelta(days=1)
    m = re.search(r"(\d+)\+?\s*(day|week|month)s?\s+ago", s)
    if m:
        return today - timedelta(days=int(m.group(1)) * _UNITS[m.group(2)])
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%b %d, %Y", "%d %b %Y", "%B %d, %Y", "%d %B %Y", "%d %b, %Y"):
        try:
            return datetime.strptime(text.strip(), fmt).date()
        except ValueError:
            continue
    m = re.match(r"(\d{4}-\d{2}-\d{2})", s)  # ISO datetime
    return date.fromisoformat(m.group(1)) if m else None
