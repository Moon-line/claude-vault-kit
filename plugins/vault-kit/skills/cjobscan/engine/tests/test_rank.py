from datetime import date, timedelta

import pytest
from helpers import job

from jobscan.rank import age_badge, rank

T = date(2026, 10, 20)


def s(id, step="▲", fit=7, in_scope=True, hard_miss=None):
    return {"id": id, "family": "People Analytics", "in_scope": in_scope, "hard_miss": hard_miss, "fit": fit,
            "reason": "r", "gap": "g", "step": step}


def jobs(*ids, **kw):
    return [job(url=f"https://x/{i}", **kw) for i in ids]


def ids_of(js):
    return {j.url.rsplit("/", 1)[1]: j.id for j in js}


def scored(js, specs):
    m = ids_of(js)
    return [s(m[k], *a) for k, *a in specs]


def test_rank_order():  # step first, then fit
    js = jobs("a", "b", "c", "d")
    out = rank(js, scored(js, [("a", "▲", 7), ("b", "▲▲", 6), ("c", "▲", 9), ("d", "=", 10)]), [], {}, T)
    m = {v: k for k, v in ids_of(js).items()}
    assert [m[r["id"]] for r in out["ranked"]] == ["b", "c", "a", "d"]
    assert [r["rank"] for r in out["ranked"]] == [1, 2, 3, 4]


def test_drops():
    js = jobs("low", "down", "out", "miss", "applied", "rejected", "ok")
    sc = scored(js, [("low", "▲", 5), ("down", "▼", 9), ("out", "▲", 9, False), ("miss", "▲", 9, True, "Nationals only"),
                     ("applied", "▲", 9), ("rejected", "▲", 9), ("ok", "▲", 6)])
    m = ids_of(js)
    out = rank(js, sc, [], {m["applied"]: "applied", m["rejected"]: "rejected"}, T)
    assert [r["id"] for r in out["ranked"]] == [m["ok"]]


def test_watchlist_tiebreak():
    a = job(url="https://x/a", org="Example Telecom")
    b = job(url="https://x/b", org="Example Foundation")
    out = rank([a, b], [s(a.id, "▲", 7), s(b.id, "▲", 7)], ["Example Foundation"], {}, T)
    assert out["ranked"][0]["id"] == b.id and out["ranked"][0]["watchlist"] is True


def test_watchlist_matches_loosely():
    a = job(url="https://x/a", org="Example Air Group")
    out = rank([a], [s(a.id)], ["Example Air"], {}, T)
    assert out["ranked"][0]["watchlist"] is True


def test_repost_sorts_lower():
    a = job(url="https://x/a", repost_count=3)
    b = job(url="https://x/b")
    out = rank([a, b], [s(a.id, "▲", 8), s(b.id, "▲", 7)], [], {}, T)
    assert [r["id"] for r in out["ranked"]] == [b.id, a.id]


@pytest.mark.parametrize("days,badge", [(0, "NEW"), (7, "NEW"), (8, "2 wks"), (14, "2 wks"), (15, "4 wks"),
                                        (28, "4 wks"), (29, "6 wks"), (45, "6 wks")])
def test_age_badge(days, badge):
    assert age_badge(job(posted=T - timedelta(days=days)), T) == badge


def test_age_badge_uses_first_seen_without_posted():
    assert age_badge(job(posted=None, first_seen=T - timedelta(days=10)), T) == "2 wks"


def test_applied_section():
    a = job(url="https://x/a")
    out = rank([a], [s(a.id)], [], {a.id: "applied"}, T)
    assert out["ranked"] == [] and [r["id"] for r in out["applied"]] == [a.id]


def test_unscored_jobs_ignored():
    a, b = job(url="https://x/a"), job(url="https://x/b")
    assert [r["id"] for r in rank([a, b], [s(a.id)], [], {}, T)["ranked"]] == [a.id]
