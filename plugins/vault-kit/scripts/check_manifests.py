"""Check every pinned skill and plugin in manifests/ still resolves on GitHub.

Usage: python check_manifests.py            (uses `gh api`, so the user's gh login; CI sets GH_TOKEN)
Prints one line per entry and exits 1 if any commit or path is missing.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

MAN = Path(__file__).resolve().parent.parent / "manifests"


def gh(path: str) -> bool:
    r = subprocess.run(["gh", "api", path, "--silent"], capture_output=True, text=True)
    return r.returncode == 0


def repo_of(url: str) -> str:
    return re.sub(r"^https://github\.com/|\.git$", "", url)


def main() -> int:
    bad = 0
    for s in json.loads((MAN / "skills.json").read_text(encoding="utf-8"))["skills"]:
        skill_md = "SKILL.md" if s["path"] == "." else f"{s['path']}/SKILL.md"
        ok = gh(f"repos/{s['repo']}/contents/{skill_md}?ref={s['sha']}")
        bad += not ok
        print(f"{'ok ' if ok else 'BAD'} skill  {s['name']:32} {s['repo']}@{s['sha'][:7]}/{s['path']}")
    for p in json.loads((MAN / "plugins.json").read_text(encoding="utf-8"))["plugins"]:
        src = p["source"]
        repo = repo_of(src["url"])
        sub = src.get("path", "")
        manifest = f"{sub}/.claude-plugin/plugin.json" if sub else ".claude-plugin/plugin.json"
        ok = gh(f"repos/{repo}/commits/{src['sha']}")
        has_manifest = ok and gh(f"repos/{repo}/contents/{manifest}?ref={src['sha']}")
        # some plugins declare everything in the marketplace entry and ship no plugin.json: warn only
        bad += not ok
        tag = "ok " if has_manifest else ("ok?" if ok else "BAD")
        print(f"{tag} plugin {p['name']:32} {repo}@{src['sha'][:7]}{'/' + sub if sub else ''}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
