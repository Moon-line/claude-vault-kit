import json
from datetime import date
from pathlib import Path
from urllib.error import URLError

import pytest

from jobscan.adapters import REGISTRY, http

FIX = Path(__file__).parent / "fixtures"
T = date(2026, 10, 20)


def serve(monkeypatch, key: str, fname: str, empty: str = ""):
    """Fake http.get: first call returns the fixture, later pages return `empty`."""
    calls = []

    def fake_get(url, **kw):
        calls.append(url)
        return (FIX / fname).read_text(encoding="utf-8") if len(calls) == 1 and key in url else empty
    monkeypatch.setattr(http, "get", fake_get)
    return calls


def check(res, org, min_jobs):
    assert res.ok, res.error
    assert len(res.jobs) >= min_jobs
    j = res.jobs[0]
    assert j.title.strip() and j.url.startswith("https://") and j.org == org


def test_successfactors(monkeypatch):
    serve(monkeypatch, "careers.example-energy.com", "successfactors.html")
    res = REGISTRY["successfactors"]({"org": "Example Energy LNG", "url": "https://careers.example-energy.com"}, T)
    check(res, "Example Energy LNG", 20)
    assert res.jobs[0].posted is not None


def test_oracle_hcm(monkeypatch):
    serve(monkeypatch, "oraclecloud", "oracle_b.json", '{"items":[{"requisitionList":[]}]}')
    cfg = {"org": "Example Health", "host": "https://fa-epxn-saasfaprod1.fa.ocs.oraclecloud.com", "site": "CX_7001"}
    res = REGISTRY["oracle_hcm"](cfg, T)
    check(res, "Example Health", 15)
    assert res.jobs[0].posted == date(2026, 10, 20) and "Ireland" in res.jobs[0].location
    assert res.jobs[0].description


def test_oracle_strips_numeric_title_prefix(monkeypatch):
    serve(monkeypatch, "oraclecloud", "oracle_a.json", '{"items":[{"requisitionList":[]}]}')
    cfg = {"org": "Example Foundation", "host": "https://fa-eolw-saasfaprod1.fa.ocs.oraclecloud.com", "site": "CX_1"}
    res = REGISTRY["oracle_hcm"](cfg, T)
    assert res.jobs[0].title == "Projects Lead"


def test_jibe(monkeypatch):
    serve(monkeypatch, "/api/jobs", "jibe_api.json", '{"jobs":[]}')
    res = REGISTRY["jibe"]({"org": "Example Energy", "url": "https://careers.example-energy.com"}, T)
    check(res, "Example Energy", 10)
    assert res.jobs[0].posted == date(2026, 10, 20)


def test_avature(monkeypatch):
    serve(monkeypatch, "SearchJobs", "avature.html")
    res = REGISTRY["avature"]({"org": "Example Air Group", "default_location": "Dublin, Ireland", "url": "https://careers.example-air.com/global/SearchJobs"}, T)
    check(res, "Example Air Group", 6)
    by_title = {j.title: j.location for j in res.jobs}
    assert by_title.get("Airline Customer Contact Centre Agent") == "Wroclaw, Poland"
    assert by_title.get("Type Rated Captain - Example Executive - BD700") == "Dublin, Ireland"


def test_jobvite_cards(monkeypatch):
    serve(monkeypatch, "example-media", "jobvite_cards.html")
    res = REGISTRY["jobvite_cards"]({"org": "Example Media Network", "url": "https://careers.example-media.net/vacancies/"}, T)
    check(res, "Example Media Network", 1)
    assert len({j.url for j in res.jobs}) == len(res.jobs)
    assert res.jobs[0].location == "United States, Washington D.C." and res.jobs[0].posted == date(2026, 9, 2)


def test_html_list(monkeypatch):
    serve(monkeypatch, "exu", "html_list.html")
    cfg = {"org": "EXU", "url": "https://www.exu.example.edu/en/careers", "link_pattern": "/en/careers/",
           "title_regex": r"View Details about (.+?)\s*,"}
    res = REGISTRY["html_list"](cfg, T)
    check(res, "EXU", 3)
    assert "Director of Communications" in {j.title for j in res.jobs}


def test_adapter_network_error_returns_failed(monkeypatch):
    def boom(url, **kw):
        raise URLError("down")
    monkeypatch.setattr(http, "get", boom)
    res = REGISTRY["successfactors"]({"org": "X", "url": "https://x"}, T)
    assert res.ok is False and "down" in res.error


def test_jobspy_block_marks_failed(monkeypatch):
    import jobscan.adapters.jobspy_src as js

    def blocked(**kw):
        raise Exception("HTTP 429 Too Many Requests")
    monkeypatch.setattr(js, "scrape_jobs", blocked)
    res = REGISTRY["jobspy"]({"sites": ["linkedin"], "terms": ["hr analyst"], "location": "Dublin, Ireland",
                               "country_indeed": "ireland", "hours_old": 1080, "results_per_term": 5}, T)
    assert res.ok is False and "429" in res.error


def test_jobspy_maps_rows(monkeypatch):
    import pandas as pd
    import jobscan.adapters.jobspy_src as js
    df = pd.DataFrame([{"site": "bayt", "title": "HR Data Analyst", "company": "Example Telecom", "location": "Dublin, Ireland",
                        "job_url": "https://www.bayt.com/en/ireland/jobs/x-1/", "date_posted": date(2026, 10, 15),
                        "description": "Workforce reporting", "min_amount": None, "max_amount": None, "currency": None,
                        "interval": None}])
    monkeypatch.setattr(js, "scrape_jobs", lambda **kw: df)
    res = REGISTRY["jobspy"]({"sites": ["bayt"], "terms": ["hr analyst"], "location": "Dublin, Ireland",
                               "country_indeed": "ireland", "hours_old": 1080, "results_per_term": 5}, T)
    assert res.ok and res.jobs[0].org == "Example Telecom" and res.jobs[0].source == "bayt"
    assert res.jobs[0].posted == date(2026, 10, 15) and res.jobs[0].salary_text is None


def test_avature_pages_by_unique_jobs(monkeypatch):
    calls = serve(monkeypatch, "SearchJobs", "avature.html")  # 6 jobs, each linked twice ("Read more")
    REGISTRY["avature"]({"org": "Example Air Group", "url": "https://careers.example-air.com/global/SearchJobs"}, T)
    assert calls[1].endswith("jobOffset=6")


@pytest.mark.parametrize("lo,hi,exp", [
    (3000.0, float("nan"), "EUR 3,000+ monthly"), (7280.0, 10920.0, "EUR 7,280–10,920 monthly"),
    (float("nan"), float("nan"), None), (None, None, None), (float("nan"), 5000.0, "EUR up to 5,000 monthly")])
def test_salary_text(lo, hi, exp):
    from jobscan.adapters.jobspy_src import _salary
    assert _salary({"min_amount": lo, "max_amount": hi, "currency": "EUR", "interval": "monthly"}) == exp
