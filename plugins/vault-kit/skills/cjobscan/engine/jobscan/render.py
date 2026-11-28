"""Ranked jobs -> Friday email HTML + page data JSON for one person.

Usage: python -m jobscan.render --person <key> --page-url URL [--today YYYY-MM-DD]
"""
import argparse
import json
import tomllib
from datetime import date
from html import escape

from jobscan.collect import ROOT, people
from jobscan.rank import REPOST_FLAG

TOP = 10
_BADGE = {"NEW": "🟢 NEW"}
_CELL = "padding:6px 8px;border-bottom:1px solid #e3e3e3;vertical-align:top"


def _failed(meta: dict) -> list[str]:
    return [s["source"] for s in meta["sources"] if not s["ok"]]


def _flags(r: dict) -> str:
    out = []
    if r["repost_count"] >= REPOST_FLAG:
        out.append(f"⚠ reposted {r['repost_count']}× since {date.fromisoformat(r['first_seen']):%b}")
    if r.get("jd_missing"):
        out.append("JD not read: judged on title")
    if r.get("internal"):
        out.append("Your employer: internal route may apply")
    if r.get("salary_text"):
        out.append(escape(r["salary_text"]))
    return " · ".join(out)


def _row(r: dict) -> str:
    flags = _flags(r)
    return (f'<tr class="job"><td style="{_CELL}">{r["rank"]}</td>'
            f'<td style="{_CELL}"><a href="{escape(r["url"])}" style="color:#1a4d8f;font-weight:bold;text-decoration:none">'
            f'{escape(r["title"])}</a> · {escape(r["org"])}<br>'
            f'<span style="color:#555;font-size:12px">Why: {escape(r["reason"])} · Gap: {escape(r["gap"])}'
            f'{"<br>" + flags if flags else ""}</span></td>'
            f'<td style="{_CELL};text-align:center">{r["fit"]}</td>'
            f'<td style="{_CELL};text-align:center">{r["step"]}</td>'
            f'<td style="{_CELL};white-space:nowrap">{_BADGE.get(r["age_badge"], r["age_badge"])}</td></tr>')


def render_email(ranked: dict, meta: dict, person: str, page_url: str, name: str | None = None) -> tuple[str, str]:
    run = date.fromisoformat(meta["run_date"])
    jobs = ranked["ranked"]
    new = sum(r["age_badge"] == "NEW" for r in jobs)
    dropped = meta["dropped"]["aged"] + meta["dropped"]["closed"]
    subject = f"Job Scan, {run:%a} {run.day} {run:%b}: {new} new for {name or person.title()}"
    failed = _failed(meta)
    head = (f"<p><b>{len(jobs)} matches</b> · {new} new · {dropped} dropped (closed or over 45 days)"
            f' · <a href="{escape(page_url)}">Open full page →</a></p>')
    if jobs:
        body = (f'<table style="border-collapse:collapse;width:100%;font-size:14px">'
                f'<tr style="text-align:left;color:#777;font-size:12px"><th>#</th><th>Role · Org</th><th>Fit</th>'
                f'<th>Step</th><th>Age</th></tr>{"".join(_row(r) for r in jobs[:TOP])}</table>')
    else:
        body = "<p>No new matches this week.</p>"
    foot = ('<p style="color:#777;font-size:12px">Fit 0–10 · Step ▲ one level up, ▲▲ two · '
            "age cap 45 days · links checked live on the run date.<br>"
            f'Failed sources: {escape(", ".join(failed)) if failed else "none"}</p>')
    html = f'<div style="font-family:Segoe UI,Arial,sans-serif;max-width:720px">{head}{body}{foot}</div>'
    return subject, html


def page_data(ranked: dict, meta: dict, person: str) -> dict:
    return {"person": person, "run_date": meta["run_date"], "fresh": ranked["ranked"], "applied": ranked["applied"],
            "dropped_this_week": meta["dropped"], "failed_sources": _failed(meta)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--person", required=True)
    ap.add_argument("--page-url", required=True)
    ap.add_argument("--today", type=date.fromisoformat, default=date.today())
    a = ap.parse_args()
    cfg = tomllib.loads((ROOT / "config/sources.toml").read_text(encoding="utf-8"))
    if a.person not in people(cfg):
        ap.error(f"--person must be one of {people(cfg)} (config [people])")
    name = cfg["people"][a.person].get("name")
    run = ROOT / "runs" / a.today.isoformat()
    cand = json.loads((run / "candidates.json").read_text(encoding="utf-8"))
    meta = {"run_date": a.today.isoformat(), "sources": cand["sources"], "dropped": cand["dropped"]}
    ranked = json.loads((run / f"ranked-{a.person}.json").read_text(encoding="utf-8"))
    subject, html = render_email(ranked, meta, a.person, a.page_url, name)
    (run / f"email-{a.person}.html").write_text(html, encoding="utf-8")
    (run / f"email-{a.person}.subject").write_text(subject, encoding="utf-8")
    (ROOT / "page").mkdir(exist_ok=True)
    (ROOT / "page" / "people.json").write_text(json.dumps(
        [{"key": k, "name": v.get("name", k.title())} for k, v in cfg["people"].items()]), encoding="utf-8")
    (ROOT / "page" / f"jobs-{a.person}.json").write_text(
        json.dumps(page_data(ranked, meta, a.person), ensure_ascii=False), encoding="utf-8")
    print(subject)


if __name__ == "__main__":
    main()
