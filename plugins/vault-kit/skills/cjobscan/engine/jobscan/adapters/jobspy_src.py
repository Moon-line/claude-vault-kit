from datetime import date

from jobspy import scrape_jobs

from jobscan.adapters import REGISTRY
from jobscan.dates import parse_posted
from jobscan.models import Job, SourceResult


def _str(v) -> str:
    return "" if v is None or v != v else str(v)


def _num(v) -> float | None:
    return None if v is None or v != v else float(v)  # NaN-safe


def _salary(row) -> str | None:
    lo, hi = _num(row.get("min_amount")), _num(row.get("max_amount"))
    if not lo and not hi:
        return None
    amount = f"{lo:,.0f}–{hi:,.0f}" if lo and hi else f"{lo:,.0f}+" if lo else f"up to {hi:,.0f}"
    return " ".join(x for x in (_str(row.get("currency")), amount, _str(row.get("interval"))) if x)


def _job(row, today: date) -> Job:
    url = _str(row.get("job_url"))
    posted = row.get("date_posted")
    return Job(Job.make_id(_str(row.get("site")), url), _str(row.get("title")).strip(), _str(row.get("company")).strip(),
               _str(row.get("location")), url, _str(row.get("site")),
               posted if isinstance(posted, date) else parse_posted(_str(posted), today), today,
               _str(row.get("description")), _salary(row))


def fetch(cfg: dict, today: date) -> SourceResult:
    """LinkedIn (guest, no login), Bayt or Indeed via JobSpy, one query per term.

    JobSpy reports blocks (e.g. LinkedIn 429) in df.attrs["errors"], not as exceptions, and a failing term
    must not lose the terms already collected: both mark the source failed but keep its jobs.
    """
    jobs, errors = [], []
    for term in cfg["terms"]:
        try:
            df = scrape_jobs(site_name=cfg["sites"], search_term=term, location=cfg["location"],
                             country_indeed=cfg["country_indeed"], hours_old=cfg["hours_old"],
                             results_wanted=cfg["results_per_term"])
        except Exception as e:
            errors.append(f"'{term}': {type(e).__name__}: {e}")
            continue
        errors += [f"'{term}': {site} {msg}" for site, msg in (df.attrs.get("errors") or {}).items()]
        jobs += [_job(row, today) for row in df.to_dict("records")]
    err = "; ".join(errors[:3]) + (f" (+{len(errors) - 3} more)" if len(errors) > 3 else "") if errors else None
    return SourceResult(cfg.get("org", "jobspy"), not errors, jobs, err)


REGISTRY["jobspy"] = fetch
