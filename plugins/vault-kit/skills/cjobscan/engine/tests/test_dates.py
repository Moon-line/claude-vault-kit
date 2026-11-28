from datetime import date

import pytest

from jobscan.dates import parse_posted
from jobscan.normalise import in_area, set_area

T = date(2026, 10, 20)


@pytest.mark.parametrize("s,exp", [
    ("3 days ago", date(2026, 10, 17)), ("Posted today", T), ("today", T),
    ("30+ days ago", date(2026, 9, 20)), ("20/10/2026", T), ("2026-10-01", date(2026, 10, 1)),
    ("Oct 5, 2026", date(2026, 10, 5)), ("2 Sep, 2026", date(2026, 9, 2)), ("19 Oct 2026", date(2026, 10, 19)), ("", None), (None, None), ("garbage", None), ("منذ 3 أيام", None),
])
def test_parse_posted_variants(s, exp):
    assert parse_posted(s, T) == exp


@pytest.mark.parametrize("loc,exp", [
    ("Dublin, Ireland", True), ("Ireland", True), ("Cork", True), ("Galway, IE", True),
    ("Dubai, UAE", False), ("Remote", False), ("Washington, D.C.", False),
])
def test_in_area(loc, exp):
    set_area(r"ireland|dublin|cork|galway|\bie\b")
    try:
        assert in_area(loc) == exp
    finally:
        set_area(None)


def test_no_area_keeps_everything():
    set_area(None)
    assert in_area("Remote") and in_area("")
