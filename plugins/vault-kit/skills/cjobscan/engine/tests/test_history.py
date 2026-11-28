from datetime import date

from helpers import job

from jobscan.history import History


def test_first_seen_persists(tmp_path):
    h = History(str(tmp_path / "h.sqlite"))
    h.observe([job(url="u1")], date(2026, 10, 1))
    out = h.observe([job(url="u1", first_seen=date(2026, 10, 20))], date(2026, 10, 20))
    assert out[0].first_seen == date(2026, 10, 1)


def test_repost_count(tmp_path):
    h = History(str(tmp_path / "h.sqlite"))
    for i, d in enumerate([date(2026, 6, 1), date(2026, 8, 1), date(2026, 10, 1)]):
        out = h.observe([job(title="HR Analyst", org="Example Foundation", url=f"u{i}")], d)
    assert out[0].repost_count == 3


def test_zero_after_nonzero_is_failure(tmp_path):
    h = History(str(tmp_path / "h.sqlite"))
    assert h.record_source("example-health", 0, True, date(2026, 10, 1)) is True
    assert h.record_source("example-health", 12, True, date(2026, 10, 8)) is True
    assert h.record_source("example-health", 0, True, date(2026, 10, 15)) is False


def test_status_roundtrip(tmp_path):
    h = History(str(tmp_path / "h.sqlite"))
    assert h.status("j1", "ana") is None
    h.set_status("j1", "ana", "applied")
    assert h.status("j1", "ana") == "applied"
    assert h.status("j1", "ben") is None


def test_feedback_pending_then_resolved(tmp_path):
    h = History(str(tmp_path / "h.sqlite"))
    h.add_feedback("ana", "j1", "down", "maintenance role")
    pending = h.pending_feedback("ana")
    assert [(p["job_id"], p["reason"]) for p in pending] == [("j1", "maintenance role")]
    h.resolve_feedback(pending[0]["id"], "hide")
    assert h.pending_feedback("ana") == []


def test_up_votes_not_pending_but_listed(tmp_path):
    h = History(str(tmp_path / "h.sqlite"))
    h.add_feedback("ana", "j1", "up", None)
    h.add_feedback("ana", "j2", "down", "sales role")
    assert [f["job_id"] for f in h.pending_feedback("ana")] == ["j2"]
    assert [f["job_id"] for f in h.votes("ana", "up")] == ["j1"]
