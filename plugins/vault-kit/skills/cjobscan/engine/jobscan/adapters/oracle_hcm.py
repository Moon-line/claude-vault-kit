import json
import re
from datetime import date

from jobscan.adapters import adapter, http
from jobscan.dates import parse_posted
from jobscan.models import Job

PAGE = 25
_DETAIL_FIELDS = ("ExternalDescriptionStr", "ExternalResponsibilitiesStr", "ExternalQualificationsStr")


def _detail(host: str, site: str, req_id: str) -> str:
    """Full job description from the requisition detail API (the list API carries almost none)."""
    try:
        data = json.loads(http.get(f'{host}/hcmRestApi/resources/latest/recruitingCEJobRequisitionDetails'
                                   f'?onlyData=true&expand=all&finder=ById;Id="{req_id}",siteNumber={site}'))
        item = (data.get("items") or [{}])[0]
        return "\n".join(http.text_of(item.get(k) or "") for k in _DETAIL_FIELDS).strip()
    except Exception:  # detail is a bonus; the list entry stands without it
        return ""


@adapter("oracle_hcm")
def fetch(cfg: dict, today: date) -> list[Job]:
    """Oracle Recruiting Cloud (Candidate Experience) public REST API."""
    host, site, jobs, offset = cfg["host"].rstrip("/"), cfg["site"], [], 0
    while True:
        data = json.loads(http.get(
            f"{host}/hcmRestApi/resources/latest/recruitingCEJobRequisitions?onlyData=true&expand=requisitionList"
            f"&finder=findReqs;siteNumber={site},limit={PAGE},offset={offset},sortBy=POSTING_DATES_DESC"))
        reqs = data["items"][0]["requisitionList"] if data.get("items") else []
        for r in reqs:
            url = f"{host}/hcmUI/CandidateExperience/en/sites/{site}/job/{r['Id']}"
            desc = _detail(host, site, r["Id"]) or "\n".join(http.text_of(r.get(k) or "") for k in (
                "ShortDescriptionStr", "ExternalResponsibilitiesStr", "ExternalQualificationsStr"))
            jobs.append(Job(Job.make_id("oracle_hcm", url), re.sub(r"^\d{6,}\.", "", r["Title"]).strip(),
                            cfg["org"], r.get("PrimaryLocation") or "", url, "oracle_hcm",
                            parse_posted(r.get("PostedDate"), today), today, desc.strip()))
        if len(reqs) < PAGE:
            return jobs
        offset += PAGE
