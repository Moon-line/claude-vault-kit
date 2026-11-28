import json
import time
from datetime import date, timedelta

import pytest
from helpers import job

from jobscan import collect, livecheck
from jobscan.adapters import REGISTRY
from jobscan.history import History
from jobscan.models import SourceResult

T = date(2026, 10, 20)


@pytest.mark.parametrize("status,final,body,exp", [
    (404, "https://a/job/1", "", False),
    (410, "https://a/job/1", "", False),
    (200, "https://a/job/1", "Sorry, we are no longer accepting applications for this job", False),
    (200, "https://a/job/1", "This position has been filled.", False),
    (200, "https://a/job/1", "Job not found", False),
    (200, "https://a/job/1", "This job is closed", False),
    (200, "https://a/jobs", "Search our jobs", False),
    (200, "https://a/search/?q=", "Search", False),
    (403, "https://a/job/1", "blocked", True),   # bot block: can't tell, keep
    (429, "https://a/job/1", "slow down", True),
    (200, "https://a/job/1", "Senior HR Analyst. Apply now.", True),
])
def test_is_live(monkeypatch, status, final, body, exp):
    monkeypatch.setattr(livecheck.http, "fetch", lambda url, **kw: (status, final, body))
    assert livecheck.is_live("https://a/job/1") is exp


def test_page_text_fills_description(monkeypatch):
    monkeypatch.setattr(livecheck.http, "fetch", lambda url, **kw: (200, url, "<p>Lead workforce planning</p>"))
    assert livecheck.check("https://a/job/1") == (True, "Lead workforce planning")


def test_collect_pipeline(monkeypatch, tmp_path):
    good = [job(title="HR Analyst", url="https://a/1", posted=T - timedelta(days=3), description="x" * 300),
            job(title="HR Analyst Dubai", url="https://a/2", location="Dubai, UAE"),
            job(title="Old Role", url="https://a/3", posted=T - timedelta(days=50))]
    monkeypatch.setitem(REGISTRY, "fake_ok", lambda cfg, today: SourceResult(cfg["org"], True, good))
    monkeypatch.setitem(REGISTRY, "fake_bad", lambda cfg, today: SourceResult(cfg["org"], False, [], "boom"))
    monkeypatch.setitem(REGISTRY, "jobspy", lambda cfg, today: SourceResult("jobspy", True, []))
    monkeypatch.setattr(livecheck, "check", lambda url: (True, ""))
    cfg = {"portal": [{"org": "Good", "adapter": "fake_ok"}, {"org": "Bad", "adapter": "fake_bad"}],
           "jobspy": {"terms": {"ana": ["a"], "ben": ["b", "a"]}}, "scope": {"location_regex": "ireland|dublin"}}
    out = collect.collect(cfg, History(str(tmp_path / "h.sqlite")), T)
    assert [j["url"] for j in out["jobs"]] == ["https://a/1"]
    assert {"source": "Bad", "ok": False, "count": 0, "error": "boom"} in out["sources"]
    assert out["dropped"] == {"aged": 1, "closed": 0, "out_of_area": 1}
    json.dumps(out)  # serialisable


def test_collect_unions_jobspy_terms(monkeypatch, tmp_path):
    seen = {}
    monkeypatch.setitem(REGISTRY, "jobspy", lambda cfg, today: seen.update(cfg) or SourceResult("jobspy", True, []))
    cfg = {"portal": [], "jobspy": {"sites": ["bayt"], "terms": {"ana": ["a", "b"], "ben": ["b", "c"]}}}
    collect.collect(cfg, History(str(tmp_path / "h.sqlite")), T)
    assert seen["terms"] == ["a", "b", "c"] and seen["sites"] == ["bayt"]


def test_check_all_parallel_by_host(monkeypatch):
    import threading
    active, peak, lock = [0], [0], threading.Lock()

    def slow_check(url):
        with lock:
            active[0] += 1
            peak[0] = max(peak[0], active[0])
        time.sleep(0.2)
        with lock:
            active[0] -= 1
        return (not url.endswith("dead"), url)
    monkeypatch.setattr(livecheck, "check", slow_check)
    urls = ["https://a.com/1", "https://a.com/dead", "https://b.com/1", "https://c.com/1"]
    out = collect.check_all(urls)
    assert out == [(True, urls[0]), (False, urls[1]), (True, urls[2]), (True, urls[3])]
    assert peak[0] == 3  # one worker per host, a.com's two checks never overlap


def test_collect_flattens_whitespace_in_title_and_org(monkeypatch, tmp_path):
    j = job(title="Business Development\nManager ", org=" First Asset &\n Facilities", url="https://a/9",
            description="x" * 300)
    monkeypatch.setitem(REGISTRY, "fake_ok", lambda cfg, today: SourceResult("Good", True, [j]))
    cfg = {"portal": [{"org": "Good", "adapter": "fake_ok"}]}
    out = collect.collect(cfg, History(str(tmp_path / "h.sqlite")), T, skip_live=True)
    assert out["jobs"][0]["title"] == "Business Development Manager"
    assert out["jobs"][0]["org"] == "First Asset & Facilities"


def test_portal_internal_flag_and_default_location(monkeypatch, tmp_path):
    seen = {}

    def fake(cfg, today):
        seen.update(cfg)
        return SourceResult(cfg["org"], True, [job(url="https://a/9", posted=T, description="x" * 300)])
    monkeypatch.setitem(REGISTRY, "fake", fake)
    monkeypatch.setattr(livecheck, "check", lambda url: (True, ""))
    cfg = {"portal": [{"org": "Mine", "adapter": "fake", "internal": True}],
           "scope": {"default_location": "Cork, Ireland"}}
    out = collect.collect(cfg, History(str(tmp_path / "h.sqlite")), T)
    assert seen["default_location"] == "Cork, Ireland"
    assert out["jobs"][0]["internal"] is True


def test_people_from_config():
    assert collect.people({"people": {"ana": {"name": "Ana"}, "ben": {}}}) == ["ana", "ben"]
