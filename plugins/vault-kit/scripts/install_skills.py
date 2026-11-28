"""Install third-party skills from manifests/skills.json, each from its pinned commit.

Usage: python install_skills.py [--all] [--only name ...] [--dest ~/.claude/skills] [--dry-run]
  default   entries with "default": true
  --all     every entry; --only picks names

Downloads https://codeload.github.com/<repo>/tar.gz/<sha> into a fresh temp folder, extracts with the safe
'data' filter, copies only the skill's folder. Never overwrites an existing skill folder; never runs anything
from the download. Prints one line per skill; exit 1 if any failed.
"""
import argparse
import io
import json
import shutil
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path

MAN = Path(__file__).resolve().parent.parent / "manifests" / "skills.json"


def fetch(repo: str, sha: str) -> bytes:
    req = urllib.request.Request(f"https://codeload.github.com/{repo}/tar.gz/{sha}",
                                 headers={"User-Agent": "claude-vault-kit-installer"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def install(entry: dict, dest: Path, cache: dict[tuple[str, str], Path], tmp: Path) -> str:
    target = dest / entry["name"]
    if target.exists():
        return "skipped (exists)"
    key = (entry["repo"], entry["sha"])
    if key not in cache:
        out = tmp / f"{len(cache)}"
        out.mkdir()
        with tarfile.open(fileobj=io.BytesIO(fetch(*key)), mode="r:gz") as tar:
            tar.extractall(out, filter="data")
        cache[key] = next(out.iterdir())  # codeload wraps everything in <repo>-<sha>/
    src = cache[key] if entry["path"] == "." else cache[key] / entry["path"]
    if not (src / "SKILL.md").is_file():
        return f"failed (no SKILL.md at {entry['path']})"
    shutil.copytree(src, target, ignore=shutil.ignore_patterns(".git", ".github", "node_modules"))
    return "installed"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--dest", default=str(Path.home() / ".claude" / "skills"))
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    entries = json.loads(MAN.read_text(encoding="utf-8"))["skills"]
    if a.only:
        entries = [e for e in entries if e["name"] in a.only]
    elif not a.all:
        entries = [e for e in entries if e.get("default")]
    dest = Path(a.dest).expanduser()
    dest.mkdir(parents=True, exist_ok=True)
    failed = 0
    with tempfile.TemporaryDirectory(prefix="vault-kit-skills-") as t:
        cache: dict[tuple[str, str], Path] = {}
        for e in entries:
            if a.dry_run:
                status = "skipped (exists)" if (dest / e["name"]).exists() else "would install"
            else:
                try:
                    status = install(e, dest, cache, Path(t))
                except Exception as ex:  # one bad download never stops the rest
                    status = f"failed ({type(ex).__name__}: {ex})"
            failed += status.startswith("failed")
            print(f"{e['name']:32} {status:18} {e['repo']}@{e['sha'][:7]}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
