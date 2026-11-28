"""Write the small synthetic career-portal pages the adapter tests read.

Each fixture keeps only the markup its adapter parses, copied from the real platform's layout, with made-up
employers and jobs. Run from this folder after changing a layout: python make_fixtures.py
"""
import json
from pathlib import Path

HERE = Path(__file__).parent
TITLES = ["Data Analyst", "Senior Data Analyst", "HR Business Partner", "Payroll Specialist", "Project Manager",
          "Financial Analyst", "IT Support Engineer", "Recruiter", "Learning Specialist", "Procurement Officer",
          "Operations Manager", "Marketing Executive", "Legal Counsel", "Facilities Coordinator", "BI Developer",
          "Workforce Planner", "Quality Engineer", "Customer Service Lead", "Accountant", "Product Owner",
          "Security Analyst", "Office Administrator"]


def write(name: str, text: str) -> None:
    (HERE / name).write_text(text, encoding="utf-8")


def successfactors() -> str:
    """SAP SuccessFactors /search/ table. Each row links the title twice (desktop + phone) like the real page."""
    rows = []
    for i, t in enumerate(TITLES):
        slug = f"/job/Dublin-{t.replace(' ', '-')}/{1000 + i}/"
        rows.append(
            f'<tr class="data-row"><td class="colTitle"><span class="jobTitle hidden-phone">'
            f'<a href="{slug}" class="jobTitle-link">{t}</a></span>'
            f'<div class="jobdetail-phone visible-phone"><span class="jobTitle visible-phone">'
            f'<a class="jobTitle-link" href="{slug}">{t}</a></span>'
            f'<span class="jobLocation visible-phone"><span class="jobLocation"> Dublin, IE </span></span></div></td>'
            f'<td class="colDate hidden-phone"><span class="jobDate">{19 - i % 9} Oct 2026 </span></td>'
            f'<td class="colLocation hidden-phone"><span class="jobLocation"> Dublin, IE </span></td></tr>')
    return f'<html><body><table id="searchresults"><tbody>{"".join(rows)}</tbody></table></body></html>'


def oracle(first_title: str, n: int, prefix: str) -> str:
    """Oracle Recruiting Cloud list API: items[0].requisitionList."""
    reqs = []
    for i in range(n):
        title = first_title if i == 0 else TITLES[i % len(TITLES)]
        reqs.append({"Id": f"{prefix}{100 + i}", "Title": title, "PostedDate": f"2026-10-{20 - i % 10:02d}",
                     "PrimaryLocation": "Dublin, Ireland", "PrimaryLocationCountry": "IE",
                     "ShortDescriptionStr": f"Purpose: deliver {title.lower()} work for the business.",
                     "ExternalQualificationsStr": None, "ExternalResponsibilitiesStr": None})
    return json.dumps({"items": [{"requisitionList": reqs}], "count": 1}, indent=1)


def jibe() -> str:
    """iCIMS / Jibe /api/jobs, 10 per page."""
    jobs = [{"data": {"slug": str(5800 + i), "title": t.upper(), "country": "Ireland", "full_location": "DUBLIN, Ireland",
                      "posted_date": f"2026-10-{20 - i:02d}T08:00:00+0000",
                      "description": f"<strong>Primary Purpose of the Job</strong><br><p>{t} role.</p>"}}
            for i, t in enumerate(TITLES[:10])]
    return json.dumps({"jobs": jobs, "totalCount": 30, "count": 10}, indent=1)


def avature() -> str:
    """Avature SearchJobs: 'City, Country | Title' for jobs abroad, plain title for HQ; each job linked twice."""
    raw = ["Wroclaw, Poland | Airline Customer Contact Centre Agent", "Uniforms Technical Specialist",
           "Type Rated First Officer Boeing", "Type Rated Captain - Example Executive - BD700",
           "Turnaround Coordinator - Join Our Talent Pool", "TS Controller (Messaging and Collaboration)"]
    out = []
    for i, r in enumerate(raw):
        url = f"https://careers.example-air.com/global/JobDetail/job-{i}/{62000 + i}"
        out.append(f'<article><h3><a class="link" href="{url}" data-au="ag-a-10"> {r} </a></h3>'
                   f'<a class="button" href="{url}" tabindex="0" aria-label="Read more {r}"> Read more </a></article>')
    return f'<html><body><section>{"".join(out)}</section></body></html>'


def jobvite_cards() -> str:
    """Vacancy cards linking to Jobvite; last h6 = location."""
    cards = [("oAikAfww", "Producer", "English Channel", "United States, Washington D.C.", "2 Sep, 2026"),
             ("pBjlBgxx", "Video Editor", "Digital", "Ireland, Dublin", "28 Aug, 2026")]
    out = []
    for jid, title, dept, loc, dt in cards:
        out.append(f'<div class="card rounded-6 border-0 j-{jid}"><div class="card-body p-0">'
                   f'<h4 class="card-title">{title}</h4><h6 class="card-subtitle fw-bold">{dept}</h6>'
                   f'<h6 class="card-subtitle fw-normal">{loc}</h6><p class="fs-14">The {title.lower()} works with the '
                   f'newsroom team.</p><div class="vac-date fs-11"><span>{dt}</span></div>'
                   f'<a class="btn" target="_blank" href="//app.jobvite.com/CompanyJobs/Job.aspx?j={jid}">View More</a>'
                   f'</div></div>')
    return f'<html><body>{"".join(out)}</body></html>'


def html_list() -> str:
    """Plain careers page: job links carry 'View Details about <title>, <dept>, Closing Date' in aria-label."""
    jobs = ["Software Engineer", "Director of Communications", "Research Associate", "Admissions Officer",
            "Lab Technician", "Grants Manager", "Librarian", "Data Steward", "Finance Officer", "IT Architect"]
    links = ['<a href="/en/careers" class="nav">Careers</a>']  # the listing itself: must be skipped
    for i, t in enumerate(jobs):
        slug = t.lower().replace(" ", "-")
        links.append(f'<a href="/en/careers/{slug}" class="btn stretched-link" aria-label="View Details about {t}, '
                     f'College of Example, Closing Date: {10 + i} Nov 2026">View</a>')
    return f'<html><body><nav>{links[0]}</nav><main>{"".join(links[1:])}</main></body></html>'


if __name__ == "__main__":
    write("successfactors.html", successfactors())
    write("oracle_a.json", oracle("100000002013.Projects Lead", 21, "A"))
    write("oracle_b.json", oracle("Physician - Interventional Radiology", 19, "B"))
    write("jibe_api.json", jibe())
    write("avature.html", avature())
    write("jobvite_cards.html", jobvite_cards())
    write("html_list.html", html_list())
    print("fixtures written")
