import hashlib
from dataclasses import asdict, dataclass, field
from datetime import date


@dataclass
class Job:
    id: str
    title: str
    org: str
    location: str
    url: str
    source: str
    posted: date | None
    first_seen: date
    description: str = ""
    salary_text: str | None = None
    also_on: list[str] = field(default_factory=list)
    repost_count: int = 0
    internal: bool = False  # posted by the user's own employer: internal route may apply

    @staticmethod
    def make_id(source: str, url: str) -> str:
        return hashlib.sha1(f"{source}|{url}".encode()).hexdigest()[:16]


@dataclass
class SourceResult:
    source: str
    ok: bool
    jobs: list[Job] = field(default_factory=list)
    error: str | None = None


def job_to_dict(job: Job) -> dict:
    d = asdict(job)
    for k in ("posted", "first_seen"):
        d[k] = d[k].isoformat() if d[k] else None
    return d


def job_from_dict(d: dict) -> Job:
    d = dict(d)
    for k in ("posted", "first_seen"):
        d[k] = date.fromisoformat(d[k]) if d.get(k) else None
    return Job(**{k: d[k] for k in Job.__dataclass_fields__ if k in d})
