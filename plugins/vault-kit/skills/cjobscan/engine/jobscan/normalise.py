import re
from dataclasses import replace

from jobscan.models import Job

_AREA: re.Pattern | None = None  # set from config [scope] location_regex; None keeps every location
_ABBREV = {"sr": "senior", "snr": "senior", "jr": "junior", "mgr": "manager", "asst": "assistant"}
_ORG_NOISE = {"the", "group", "corporation", "company", "co", "network", "media", "wll", "llc", "ltd", "inc", "plc", "gmbh"}


def set_area(pattern: str | None) -> None:
    """Locations the search covers, as a case-insensitive regex (e.g. "dublin|cork|ireland")."""
    global _AREA
    _AREA = re.compile(pattern, re.I) if pattern else None


def in_area(location: str) -> bool:
    return _AREA is None or bool(_AREA.search(location or ""))


def norm_title(t: str) -> str:
    t = re.sub(r"\([^)]*\)|\[[^]]*\]", " ", t.lower()).replace("&", " and ")
    parts = re.split(r"\s[–—-]\s", t, maxsplit=1)
    if len(parts) == 2 and _AREA is not None and in_area(parts[1]):  # "Title – City"
        t = parts[0]
    words = re.sub(r"[^\w\s]", " ", t).split()
    return " ".join(_ABBREV.get(w, w) for w in words)


def org_key(org: str) -> str:
    words = re.sub(r"[^\w\s]", " ", org.lower()).split()
    return " ".join(w for w in words if w not in _ORG_NOISE) or org.lower()


def _org(org: str, aliases: dict[str, str]) -> str:
    low = org.lower()
    return next((org_key(v) for k, v in aliases.items() if k in low), org_key(org))


def dedupe(jobs: list[Job], portal_sources: set[str], aliases: dict[str, str] | None = None) -> list[Job]:
    """One job per (org, normalised title); the org's own portal link wins, others go to also_on.
    `aliases` maps a lower-case name fragment to its parent org (e.g. a subsidiary -> its group)."""
    groups: dict[tuple[str, str], list[Job]] = {}
    for j in jobs:
        groups.setdefault((_org(j.org, aliases or {}), norm_title(j.title)), []).append(j)
    out = []
    for grp in groups.values():
        grp.sort(key=lambda j: j.source not in portal_sources)
        keep, rest = grp[0], grp[1:]
        out.append(replace(keep, also_on=keep.also_on + [r.url for r in rest]))
    return out
