"""Wire the vault into Claude Code: Skills link, global CLAUDE.md pointer, kit config file.

Usage: python link.py --vault <vault_root> [--claude-dir ~/.claude] [--dry-run]

- <vault>/04-Resources/Skills  ->  <claude-dir>/skills   (Windows junction, macOS/Linux symlink)
- <claude-dir>/CLAUDE.md gets the ungated pointer between vault-kit markers; text outside the markers is kept
- prints what it did; never deletes a real folder (an existing non-link Skills folder is reported, not touched)
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

START, END = "<!-- vault-kit:start -->", "<!-- vault-kit:end -->"


def pointer(vault: str) -> str:
    return (f"{START}\n"
            "Before the first reply of any session, however casual: read\n"
            f"{vault}/Instructions.md and follow it exactly. It is\n"
            "authoritative and overrides anything remembered.\n\n"
            "Never guess a vault path. One ENOENT is not proof a file is missing.\n"
            f"{END}\n")


def write_pointer(claude_md: Path, vault: str, dry: bool) -> str:
    block = pointer(vault)
    text = claude_md.read_text(encoding="utf-8") if claude_md.exists() else ""
    if START in text and END in text:
        head, rest = text.split(START, 1)
        after = rest.split(END, 1)[1].lstrip("\n")
        new = head + block + ("\n" + after if after else "")
        verb = "updated"
    else:
        new = block + ("\n" + text if text else "")
        verb = "added"
    if new == text:
        return "CLAUDE.md pointer: already current"
    if not dry:
        claude_md.parent.mkdir(parents=True, exist_ok=True)
        claude_md.write_text(new, encoding="utf-8", newline="\n")
    return f"CLAUDE.md pointer: {verb} ({claude_md})"


def is_link(p: Path) -> bool:
    return p.is_symlink() or (os.name == "nt" and p.exists() and bool(os.path.isjunction(p)))


def link_skills(vault: Path, skills: Path, dry: bool) -> str:
    link = vault / "04-Resources" / "Skills"
    skills.mkdir(parents=True, exist_ok=True)
    if is_link(link):
        return f"Skills link: present ({link})"
    if link.exists():
        return f"Skills link: NOT made, a real folder is at {link} (move its contents to {skills}, delete it, rerun)"
    if dry:
        return f"Skills link: would link {link} -> {skills}"
    link.parent.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        r = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(skills)], capture_output=True, text=True)
        if r.returncode:
            return f"Skills link: failed ({(r.stdout + r.stderr).strip()})"
    else:
        link.symlink_to(skills, target_is_directory=True)
    return f"Skills link: made {link} -> {skills}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vault", required=True)
    ap.add_argument("--claude-dir", default=str(Path.home() / ".claude"))
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    vault = Path(a.vault).expanduser().resolve()
    claude = Path(a.claude_dir).expanduser()
    if not (vault / "Instructions.md").exists():
        print(f"no Instructions.md in {vault}: run make_vault.py first")
        return 1
    lines = [link_skills(vault, claude / "skills", a.dry_run),
             write_pointer(claude / "CLAUDE.md", vault.as_posix(), a.dry_run)]
    print("\n".join(lines))
    return 1 if any("failed" in ln or "NOT made" in ln for ln in lines) else 0


if __name__ == "__main__":
    sys.exit(main())
