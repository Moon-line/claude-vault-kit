"""Run every source once and write runs/<date>/candidates.json.

Usage: python -m jobscan.collect [--today YYYY-MM-DD] [--skip-live]
Workspace (config/, data/, runs/, page/) = $JOBSCAN_HOME, else the current directory.
"""
import argparse
import json
import os
import tomllib
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

from jobscan import livecheck
from jobscan.adapters import REGISTRY
from jobscan.history import History
from jobscan.models import job_to_dict
from jobscan.normalise import dedupe, in_area, set_area

ROOT = Path(os.environ.get("JOBSCAN_HOME") or Path.cwd()).resolve()
MAX_AGE_DAYS = 45
MIN_DESC = 200
SITE_NAMES = {"linkedin": "LinkedIn", "bayt": "Bayt", "indeed": "Indeed", "glassdoor": "Glassdoor",
              "google": "Google Jobs", "zip_recruiter": "ZipRecruiter", "naukri": "Naukri"}


def _sources(cfg: dict) -> list[tuple[str, dict]]:
    default_loc = cfg.get("scope", {}).get("default_location", "")
    out = [(p["adapter"], {"default_location": default_loc, **p}) for p in cfg.get("portal", [])]
    js = dict(cfg.get("jobspy", {}))
    terms = js.pop("terms", {})
    js["terms"] = list(dict.fromkeys(t for person in terms.values() for t in person))
    if js["terms"]:  # one source per board, so one blocked board doesn't hide or sink the others
        out += [("jobspy", {**js, "org": SITE_NAMES.get(s, s), "sites": [s]}) for s in js.get("sites", [])]
    return out


def people(cfg: dict) -> list[str]:
    """Person keys from config [people]; each has a profile file."""
    return list(cfg.get("people", {}))


def check_all(urls: list[str]) -> list[tuple[bool, str]]:
    """livecheck.check for every url: one worker per host, so hosts run in parallel and each host still
    sees one request at a time with the per-host delay. Results in input order."""
    by_host: dict[str, list[int]] = {}
    for i, u in enumerate(urls):
        by_host.setdefault(urlparse(u).netloc, []).append(i)
    out: list[tuple[bool, str]] = [(True, "")] * len(urls)
    done = [0]

    def run(idxs: list[int]) -> None:
        for i in idxs:
            out[i] = livecheck.check(urls[i])
            done[0] += 1
            if done[0] % 100 == 0:
                print(f"live check {done[0]}/{len(urls)}", flush=True)
    with ThreadPoolExecutor(max_workers=max(1, min(16, len(by_host)))) as pool:
        list(pool.map(run, by_host.values()))
    return out


def collect(cfg: dict, history: History, today: date, skip_live: bool = False) -> dict:
    set_area(cfg.get("scope", {}).get("location_regex"))
    internal = {p["org"] for p in cfg.get("portal", []) if p.get("internal")}
    sources, raw = [], []
    portal_sources = {p["adapter"] for p in cfg.get("portal", [])}
    srcs = _sources(cfg)
    for i, (name, scfg) in enumerate(srcs, 1):
        res = REGISTRY[name](scfg, today)
        ok = res.ok and history.record_source(res.source, len(res.jobs), res.ok, today)
        err = res.error if res.ok is False else (None if ok else "far fewer jobs than its last good run: layout change?")
        sources.append({"source": res.source, "ok": ok, "count": len(res.jobs), "error": err})
        print(f"[{i}/{len(srcs)}] {res.source}: {len(res.jobs)} jobs{'' if ok else ' FAILED ' + str(err)}", flush=True)
        raw += [replace(j, title=" ".join(j.title.split()), org=" ".join(j.org.split()),
                        internal=j.internal or res.source in internal) for j in res.jobs]

    dropped = {"aged": 0, "closed": 0, "out_of_area": 0}
    local = [j for j in raw if in_area(j.location)]
    dropped["out_of_area"] = len(raw) - len(local)
    jobs, fresh = history.observe(dedupe(local, portal_sources, cfg.get("aliases")), today), []
    for j in jobs:
        if (today - (j.posted or j.first_seen)).days > MAX_AGE_DAYS:
            dropped["aged"] += 1
        else:
            fresh.append(j)

    keep = []
    checks = [(True, "")] * len(fresh) if skip_live else check_all([j.url for j in fresh])
    for j, (live, text) in zip(fresh, checks):
        if not live:
            dropped["closed"] += 1
            continue
        loc = livecheck.last_location(j.url)  # Avature lists jobs abroad without a city; its page says
        if loc and not in_area(loc):
            dropped["out_of_area"] += 1
            continue
        keep.append(replace(j, description=text) if len(j.description) < MIN_DESC and text else j)
    return {"jobs": [job_to_dict(j) for j in keep], "sources": sources, "dropped": dropped}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--today", type=date.fromisoformat, default=date.today())
    ap.add_argument("--skip-live", action="store_true")
    a = ap.parse_args()
    cfg = tomllib.loads((ROOT / "config/sources.toml").read_text(encoding="utf-8"))
    (ROOT / "data").mkdir(exist_ok=True)
    out = collect(cfg, History(str(ROOT / "data/jobscan.sqlite")), a.today, a.skip_live)
    run = ROOT / "runs" / a.today.isoformat()
    run.mkdir(parents=True, exist_ok=True)
    (run / "candidates.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"candidates: {len(out['jobs'])} · dropped {out['dropped']} · failed "
          f"{[s['source'] for s in out['sources'] if not s['ok']]} -> {run / 'candidates.json'}")


if __name__ == "__main__":
    main()
