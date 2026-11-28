from helpers import job

from jobscan.normalise import dedupe, norm_title, set_area


def test_norm_title():
    set_area("dublin")
    try:
        assert norm_title("Sr. HR Data Analyst (Fixed-Term) – Dublin") == norm_title("Senior HR Data Analyst")
    finally:
        set_area(None)
    assert norm_title("Analyst – Payments") == "analyst payments"  # no area set: suffix kept


def test_dedupe_title_variants():
    a = job(source="linkedin", org="Example Foundation", title="Sr. HR Data Analyst", url="L")
    b = job(source="oracle_hcm", org="Example Foundation", title="Senior HR Data Analyst", url="P")
    out = dedupe([a, b], portal_sources={"oracle_hcm"})
    assert len(out) == 1 and out[0].url == "P" and out[0].also_on == ["L"]


def test_dedupe_keeps_different_orgs():
    assert len(dedupe([job(org="Example Foundation", title="HR Analyst"), job(org="QIA", title="HR Analyst")], set())) == 2


def test_dedupe_org_name_variants():
    a = job(org="Example Air Group", title="HR Analyst", source="linkedin")
    b = job(org="Example Air", title="HR Analyst", source="bayt")
    assert len(dedupe([a, b], set())) == 1
