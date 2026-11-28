import json
from datetime import date

from jobscan.models import Job, job_from_dict, job_to_dict


def test_roundtrip():
    j = Job(id=Job.make_id("linkedin", "https://x/1"), title="HR Analyst", org="Example Foundation", location="Dublin, Ireland",
            url="https://x/1", source="linkedin", posted=date(2026, 10, 1), first_seen=date(2026, 10, 20),
            description="d", salary_text=None, also_on=[], repost_count=0, internal=False)
    assert job_from_dict(json.loads(json.dumps(job_to_dict(j)))) == j


def test_id_stable():
    assert Job.make_id("bayt", "u") == Job.make_id("bayt", "u") != Job.make_id("bayt", "v")
