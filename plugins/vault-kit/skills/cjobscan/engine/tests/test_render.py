from datetime import date

from jobscan.render import page_data, render_email

META = {"run_date": "2026-10-23", "dropped": {"aged": 4, "closed": 2, "out_of_area": 9},
        "sources": [{"source": "Example Health", "ok": True, "count": 19, "error": None},
                    {"source": "EXU", "ok": False, "count": 0, "error": "HTTPError: HTTP 503"}]}


def rec(i, badge="NEW", **kw):
    r = {"id": f"id{i}", "rank": i, "title": f"Lead Workforce Analyst {i}", "org": "Example Energy LNG",
         "url": f"https://x/{i}", "fit": 8, "step": "▲", "age_badge": badge, "reason": "workforce planning + Power BI",
         "gap": "Python preferred", "repost_count": 0, "internal": False, "salary_text": None, "watchlist": True,
         "first_seen": "2026-06-10", "family": "Workforce Analytics"}
    return {**r, **kw}


def test_subject():
    ranked = {"ranked": [rec(i, "NEW" if i <= 7 else "2 wks") for i in range(1, 10)], "applied": []}
    subject, _ = render_email(ranked, META, "ana", "https://claude.ai/p")
    assert subject == "Job Scan, Fri 23 Oct: 7 new for Ana"


def test_render_email_top10():
    ranked = {"ranked": [rec(i) for i in range(1, 16)], "applied": []}
    ranked["ranked"][0].update(repost_count=3, internal=True, salary_text="EUR 25,000–30,000 month")
    _, html = render_email(ranked, META, "ana", "https://claude.ai/p")
    assert html.count('class="job"') == 10
    for part in ("Lead Workforce Analyst 1", "Example Energy LNG", "workforce planning + Power BI", "Python preferred",
                 "▲", "NEW", "reposted 3× since Jun", "Your employer: internal route may apply", "EUR 25,000–30,000 month",
                 "https://claude.ai/p"):
        assert part in html
    assert "Lead Workforce Analyst 11" not in html


def test_no_salary_text_when_none():
    _, html = render_email({"ranked": [rec(1)], "applied": []}, META, "ana", "u")
    assert "None" not in html


def test_render_email_empty():
    subject, html = render_email({"ranked": [], "applied": []}, META, "ben", "u")
    assert subject == "Job Scan, Fri 23 Oct: 0 new for Ben"
    assert "No new matches this week" in html and "6 dropped" in html


def test_failed_sources_listed():
    _, html = render_email({"ranked": [], "applied": []}, META, "ana", "u")
    assert "EXU" in html and "Example Health" not in html.split("Failed sources")[1]


def test_html_escapes_titles():
    _, html = render_email({"ranked": [rec(1, title="Analyst <script>")], "applied": []}, META, "ana", "u")
    assert "<script>" not in html and "Analyst &lt;script&gt;" in html


def test_page_data_shape():
    d = page_data({"ranked": [rec(1)], "applied": [rec(2)]}, META, "ana")
    assert set(d) == {"person", "run_date", "fresh", "applied", "dropped_this_week", "failed_sources"}
    assert d["person"] == "ana" and d["fresh"][0]["id"] == "id1" and d["failed_sources"] == ["EXU"]
    assert d["dropped_this_week"] == {"aged": 4, "closed": 2, "out_of_area": 9}
