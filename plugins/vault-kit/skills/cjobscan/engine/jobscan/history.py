import json
import sqlite3
from dataclasses import replace
from datetime import date

from jobscan.models import Job, job_from_dict, job_to_dict
from jobscan.normalise import norm_title, org_key

COLLAPSE = 0.2  # a source returning under 20% of its last non-zero count is flagged
_SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY, org_key TEXT, norm_title TEXT,
    first_seen TEXT, last_seen TEXT, data_json TEXT);
CREATE TABLE IF NOT EXISTS status(job_id TEXT, person TEXT, status TEXT, updated TEXT,
    PRIMARY KEY(job_id, person));
CREATE TABLE IF NOT EXISTS sources(name TEXT, day TEXT, count INTEGER, ok INTEGER);
CREATE TABLE IF NOT EXISTS feedback(id INTEGER PRIMARY KEY AUTOINCREMENT, person TEXT, job_id TEXT,
    vote TEXT, reason TEXT, created TEXT, action TEXT);
"""


class History:
    def __init__(self, path: str):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(_SCHEMA)

    def observe(self, jobs: list[Job], today: date) -> list[Job]:
        """Record sightings; return jobs with first_seen and repost_count from history."""
        out = []
        for j in jobs:
            ok, nt = org_key(j.org), norm_title(j.title)
            row = self.db.execute("SELECT first_seen FROM jobs WHERE id=?", (j.id,)).fetchone()
            first = date.fromisoformat(row["first_seen"]) if row else today
            self.db.execute(
                "INSERT INTO jobs VALUES(?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET last_seen=excluded.last_seen,"
                " data_json=excluded.data_json",
                (j.id, ok, nt, first.isoformat(), today.isoformat(), json.dumps(job_to_dict(j))))
            reposts = self.db.execute("SELECT COUNT(*) FROM jobs WHERE org_key=? AND norm_title=?",
                                      (ok, nt)).fetchone()[0]
            out.append(replace(j, first_seen=first, repost_count=reposts))
        self.db.commit()
        return out

    def set_status(self, job_id: str, person: str, status: str) -> None:
        self.db.execute("INSERT OR REPLACE INTO status VALUES(?,?,?,date('now'))", (job_id, person, status))
        self.db.commit()

    def status(self, job_id: str, person: str) -> str | None:
        row = self.db.execute("SELECT status FROM status WHERE job_id=? AND person=?", (job_id, person)).fetchone()
        return row["status"] if row else None

    def record_source(self, name: str, count: int, ok: bool, today: date) -> bool:
        """False when a source looks broken: it returned jobs before (last non-zero run) and now returns none,
        or under COLLAPSE of that count. Stays False every run until the source recovers."""
        last = self.db.execute("SELECT count FROM sources WHERE name=? AND count>0 ORDER BY day DESC LIMIT 1",
                               (name,)).fetchone()
        self.db.execute("INSERT INTO sources VALUES(?,?,?,?)", (name, today.isoformat(), count, int(ok)))
        self.db.commit()
        return not (ok and last and count < COLLAPSE * last["count"])

    def applied_jobs(self, person: str) -> list[Job]:
        rows = self.db.execute("SELECT j.data_json FROM status s JOIN jobs j ON j.id = s.job_id "
                               "WHERE s.person=? AND s.status='applied'", (person,))
        return [job_from_dict(json.loads(r["data_json"])) for r in rows]

    def add_feedback(self, person: str, job_id: str, vote: str, reason: str | None) -> None:
        self.db.execute("INSERT INTO feedback(person, job_id, vote, reason, created) VALUES(?,?,?,?,date('now'))",
                        (person, job_id, vote, reason))
        self.db.commit()

    def pending_feedback(self, person: str) -> list[dict]:
        """Unresolved 👎 votes: each needs a decision (hide only, exclude keyword, exclude family, scorer wrong)."""
        rows = self.db.execute("SELECT * FROM feedback WHERE person=? AND action IS NULL AND vote='down' ORDER BY id",
                               (person,))
        return [dict(r) for r in rows]

    def votes(self, person: str, vote: str, limit: int = 20) -> list[dict]:
        """Most recent votes of one kind ('up' / 'down'), newest first: calibration examples for the scorer."""
        rows = self.db.execute("SELECT * FROM feedback WHERE person=? AND vote=? ORDER BY id DESC LIMIT ?",
                               (person, vote, limit))
        return [dict(r) for r in rows]

    def resolve_feedback(self, id: int, action: str) -> None:
        self.db.execute("UPDATE feedback SET action=? WHERE id=?", (action, id))
        self.db.commit()
