from datetime import date

from jobscan.models import Job


def job(title="HR Analyst", org="Example Foundation", url=None, source="linkedin", posted=None,
        first_seen=date(2026, 10, 20), location="Dublin, Ireland", description="JD " * 100, **kw) -> Job:
    url = url or f"https://x/{source}/{title}/{org}"
    return Job(id=Job.make_id(source, url), title=title, org=org, location=location, url=url,
               source=source, posted=posted, first_seen=first_seen, description=description, **kw)
