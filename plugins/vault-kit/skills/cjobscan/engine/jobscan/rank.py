"""Merge candidates with Claude's scores and rank them for one person.

Usage: python -m jobscan.rank --person <key> [--today YYYY-MM-DD]
"""
import argparse
import json
import tomllib
from datetime import date

from jobscan.collect import ROOT, people
from jobscan.history import History
from jobscan.models import Job, job_from_dict, job_to_dict
from jobscan.normalise import org_key

FIT_FLOOR = 6
STEP_ORDER = {"▲▲": 0, "▲": 1, "=": 2}
REPOST_FLAG = 3
MIN_JD = 200  # chars; below this the scorer only saw the title


def age_badge(job: Job, today: date) -> str:
    days = (today - (job.posted or job.first_seen)).days
    return "NEW" if days <= 7 else "2 wks" if days <= 14 else "4 wks" if days <= 28 else "6 wks"


def _on_watchlist(org: str, watch: list[str]) -> bool:
    k = org_key(org)
    return any(org_key(w) in k or k in org_key(w) for w in watch if org_key(w))


def rank(jobs: list[Job], scored: list[dict], watch: list[str], statuses: dict[str, str], today: date) -> dict:
    by_id = {s["id"]: s for s in scored}
    ranked, applied = [], []
    for j in jobs:
        s = by_id.get(j.id)
        status = statuses.get(j.id)
        if not s and status != "applied":
            continue
        s = s or {"id": j.id, "family": "", "in_scope": True, "hard_miss": None, "fit": 0, "reason": "",
                  "gap": "", "step": "="}
        jd_missing = len(j.description) < MIN_JD
        rec = {**job_to_dict(j), **s, "age_badge": age_badge(j, today), "watchlist": _on_watchlist(j.org, watch),
               "jd_missing": jd_missing}
        if jd_missing:  # judged on the title alone: keep it, but never above the floor
            rec["fit"] = min(rec["fit"], FIT_FLOOR)
        if status == "applied":
            applied.append(rec)
        elif status != "rejected" and s["in_scope"] and not s["hard_miss"] and rec["fit"] >= FIT_FLOOR \
                and s["step"] in STEP_ORDER:
            ranked.append(rec)
    ranked.sort(key=lambda r: (STEP_ORDER[r["step"]], r["repost_count"] >= REPOST_FLAG,
                               -(r["fit"] + 0.5 * r["watchlist"])))
    for i, r in enumerate(ranked, 1):
        r["rank"] = i
    return {"ranked": ranked, "applied": applied}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--person", required=True)
    ap.add_argument("--today", type=date.fromisoformat, default=date.today())
    a = ap.parse_args()
    cfg = tomllib.loads((ROOT / "config/sources.toml").read_text(encoding="utf-8"))
    if a.person not in people(cfg):
        ap.error(f"--person must be one of {people(cfg)} (config [people])")
    run = ROOT / "runs" / a.today.isoformat()
    jobs = [job_from_dict(d) for d in json.loads((run / "candidates.json").read_text(encoding="utf-8"))["jobs"]]
    scored = json.loads((run / f"scored-{a.person}.json").read_text(encoding="utf-8"))
    watch = cfg.get("watchlist", {}).get(a.person, [])
    h = History(str(ROOT / "data/jobscan.sqlite"))
    seen = {j.id for j in jobs}
    jobs += [j for j in h.applied_jobs(a.person) if j.id not in seen]  # tracked until closed, even if not scraped
    statuses = {j.id: st for j in jobs if (st := h.status(j.id, a.person))}
    out = rank(jobs, scored, watch, statuses, a.today)
    (run / f"ranked-{a.person}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{a.person}: {len(out['ranked'])} ranked, {len(out['applied'])} applied")


if __name__ == "__main__":
    main()
