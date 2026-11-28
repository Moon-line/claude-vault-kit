"""Final-review findings C1-C3, I1-I5: each test reproduces one finding."""
import http.client
import http.server
import json
import threading
import time
from datetime import date

import pandas as pd
from helpers import job

from jobscan import collect, livecheck
from jobscan.adapters import REGISTRY, http as jhttp
from jobscan.history import History
from jobscan.models import SourceResult
from jobscan.normalise import dedupe, norm_title
from jobscan.rank import rank
from jobscan.render import render_email

T = date(2026, 10, 20)
JS = {"sites": ["linkedin"], "terms": ["a", "b"], "location": "Dublin, Ireland", "country_indeed": "ireland",
      "hours_old": 1080, "results_per_term": 5}


def row(title="HR Analyst", site="linkedin"):
    return {"site": site, "title": title, "company": "X", "location": "Dublin, Ireland", "job_url": f"https://x/{title}",
            "date_posted": T, "description": "d", "min_amount": None, "max_amount": None, "currency": None,
            "interval": None}


# C1: the deadline must hold on a real socket that trickles bytes
def test_fetch_deadline_real_socket(monkeypatch):
    class Trickle(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            for _ in range(60):
                self.wfile.write(b"a")
                self.wfile.flush()
                time.sleep(0.1)

        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Trickle)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    monkeypatch.setattr(jhttp, "DELAY", 0)
    t = time.monotonic()
    status, _, body = jhttp.fetch(f"http://127.0.0.1:{srv.server_port}/", deadline=0.5)
    srv.shutdown()
    assert time.monotonic() - t < 2.5 and status == 200 and body


# I3: any exception in a live check must not crash collect
def test_check_survives_unexpected_exception(monkeypatch):
    def boom(url, **kw):
        raise http.client.IncompleteRead(b"")
    monkeypatch.setattr(livecheck.http, "fetch", boom)
    assert livecheck.check("https://a/1") == (True, "")


# C2: a source that stays at 0 keeps being flagged; a collapse is flagged too
def test_source_zero_stays_flagged(tmp_path):
    h = History(str(tmp_path / "h.sqlite"))
    flags = [h.record_source("qe", n, True, date(2026, 10, d)) for n, d in [(5, 1), (0, 8), (0, 15), (0, 22)]]
    assert flags == [True, False, False, False]


def test_source_collapse_flagged(tmp_path):
    h = History(str(tmp_path / "h.sqlite"))
    assert h.record_source("qe", 231, True, date(2026, 10, 1))
    assert h.record_source("qe", 5, True, date(2026, 10, 8)) is False


# C3: JobSpy reports blocks in df.attrs, not exceptions; keep partial results; one source per site
def test_jobspy_reads_attrs_errors(monkeypatch):
    import jobscan.adapters.jobspy_src as js

    def fake(**kw):
        df = pd.DataFrame([row()])
        df.attrs["errors"] = {"linkedin": "429 blocked"}
        return df
    monkeypatch.setattr(js, "scrape_jobs", fake)
    res = REGISTRY["jobspy"]({**JS, "terms": ["a"]}, T)
    assert res.ok is False and "429" in res.error and len(res.jobs) == 1


def test_jobspy_term_failure_keeps_earlier_terms(monkeypatch):
    import jobscan.adapters.jobspy_src as js
    calls = []

    def fake(**kw):
        calls.append(kw["search_term"])
        if kw["search_term"] == "b":
            raise RuntimeError("boom")
        return pd.DataFrame([row()])
    monkeypatch.setattr(js, "scrape_jobs", fake)
    res = REGISTRY["jobspy"](JS, T)
    assert calls == ["a", "b"] and len(res.jobs) == 1 and res.ok is False and "boom" in res.error


def test_jobspy_has_no_deprecated_argument(monkeypatch):
    import jobscan.adapters.jobspy_src as js
    seen = {}
    monkeypatch.setattr(js, "scrape_jobs", lambda **kw: seen.update(kw) or pd.DataFrame([]))
    REGISTRY["jobspy"]({**JS, "terms": ["a"]}, T)
    assert "linkedin_fetch_description" not in seen


def test_collect_runs_jobspy_once_per_site(monkeypatch, tmp_path):
    sites = []
    monkeypatch.setitem(REGISTRY, "jobspy",
                        lambda cfg, today: sites.append((cfg["org"], cfg["sites"])) or SourceResult(cfg["org"], True, []))
    cfg = {"portal": [], "jobspy": {"sites": ["linkedin", "bayt"], "terms": {"ana": ["a"]}}}
    out = collect.collect(cfg, History(str(tmp_path / "h.sqlite")), T)
    assert sites == [("LinkedIn", ["linkedin"]), ("Bayt", ["bayt"])]
    assert [s["source"] for s in out["sources"]] == ["LinkedIn", "Bayt"]


# I1: keep the job description, not page chrome
def _page(monkeypatch, html):
    monkeypatch.setattr(livecheck.http, "fetch", lambda url, **kw: (200, url, html))


def test_extract_linkedin_description(monkeypatch):
    _page(monkeypatch, '<nav>Sign in Join now</nav><div class="show-more-less-html__markup">Lead workforce '
                       'planning</div><h2>Similar jobs</h2><a>Maintenance Manager</a>')
    assert livecheck.check("https://www.linkedin.com/jobs/view/1") == (True, "Lead workforce planning")


def test_extract_successfactors_description(monkeypatch):
    _page(monkeypatch, '<div>Cookie banner and menu</div><span class="jobdescription"><p>Plan the workforce</p>'
                       '</span><footer>Similar jobs</footer>')
    assert livecheck.check("https://careers.example-energy.com/job/x/1/")[1] == "Plan the workforce"


def test_extract_avature_description(monkeypatch):
    _page(monkeypatch, "<p>Menu</p><p>Location</p><p>Ireland-Dublin</p><p>Description</p><p>Run manpower plans</p>")
    assert livecheck.check("https://careers.example-air.com/global/JobDetail/x/1")[1].startswith("Run manpower plans")


def test_oracle_fetches_detail_description(monkeypatch):
    from pathlib import Path
    fix = (Path(__file__).parent / "fixtures" / "oracle_a.json").read_text(encoding="utf-8")

    def fake_get(url, **kw):
        if "recruitingCEJobRequisitionDetails" in url:
            return json.dumps({"items": [{"ExternalDescriptionStr": "<p>Full JD here</p>"}]})
        return fix if "offset=0" in url else '{"items":[{"requisitionList":[]}]}'
    monkeypatch.setattr(jhttp, "get", fake_get)
    res = REGISTRY["oracle_hcm"]({"org": "Example Foundation", "host": "https://h", "site": "CX_1"}, T)
    assert "Full JD here" in res.jobs[0].description


def test_rank_flags_and_caps_jobs_without_description():
    a = job(url="https://x/a", description="")
    sc = [{"id": a.id, "family": "f", "in_scope": True, "hard_miss": None, "fit": 9, "reason": "r", "gap": "g",
           "step": "▲"}]
    r = rank([a], sc, [], {}, T)["ranked"][0]
    assert r["fit"] == 6 and r["jd_missing"] is True
    meta = {"run_date": "2026-10-20", "dropped": {"aged": 0, "closed": 0, "out_of_area": 0}, "sources": []}
    assert "JD not read" in render_email({"ranked": [{**r, "rank": 1}], "applied": []}, meta, "ana", "u")[1]


# I2: Avature jobs abroad are caught from the detail page's Location field
def test_collect_drops_avature_job_located_abroad(monkeypatch, tmp_path):
    j = job(title="Talent Acquisition Specialist - AMD", source="avature", url="https://air/1", location="Dublin, Ireland")
    monkeypatch.setitem(REGISTRY, "fake", lambda cfg, today: SourceResult("Air", True, [j]))
    monkeypatch.setattr(livecheck, "check", lambda url: (True, "Run hiring"))
    monkeypatch.setattr(livecheck, "last_location", lambda url: "India-Ahmedabad", raising=False)
    out = collect.collect({"portal": [{"org": "Air", "adapter": "fake"}], "scope": {"location_regex": "ireland|dublin"}}, History(str(tmp_path / "h.sqlite")), T)
    assert out["jobs"] == [] and out["dropped"]["out_of_area"] == 1


def test_avature_location_parsed_from_page(monkeypatch):
    _page(monkeypatch, "<p>General Information</p><p>Location</p><p>India-Ahmedabad</p><p>Description</p><p>x</p>")
    url = "https://careers.example-air.com/global/JobDetail/x/2"
    livecheck.check(url)
    assert livecheck.last_location(url) == "India-Ahmedabad"


# I4: '&' vs 'and'; parent/child org aliases
def test_norm_title_ampersand():
    assert norm_title("Learning & Development Specialist") == norm_title("Learning and Development Specialist")


def test_dedupe_org_aliases():
    a = job(org="Example Air Group", title="Remuneration and Manpower Planning Business Partner", source="avature")
    b = job(org="Example Airport", title="Remuneration and Manpower Planning Business Partner")
    out = dedupe([a, b], {"avature"}, aliases={"example airport": "example air"})
    assert len(out) == 1 and out[0].source == "avature"


# I5: applied jobs stay tracked even when no longer scraped or scored
def test_history_applied_jobs(tmp_path):
    h = History(str(tmp_path / "h.sqlite"))
    a = job(url="https://x/a")
    h.observe([a], T)
    h.set_status(a.id, "ana", "applied")
    assert [j.id for j in h.applied_jobs("ana")] == [a.id] and h.applied_jobs("ben") == []


def test_rank_keeps_applied_without_score():
    a = job(url="https://x/a")
    out = rank([a], [], [], {a.id: "applied"}, T)
    assert [r["id"] for r in out["applied"]] == [a.id] and out["applied"][0]["fit"] is not None


def test_extract_handles_nested_tags(monkeypatch):
    _page(monkeypatch, '<span class="jobdescription"><span><b>Purpose</b></span><p>Plan the workforce</p>'
                       '<span>Lead analysts</span></span><div>Similar jobs</div><a>Process Engineer</a>')
    text = livecheck.check("https://careers.example-energy.com/job/x/2/")[1]
    assert "Lead analysts" in text and "Process Engineer" not in text
