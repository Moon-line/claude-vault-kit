"""Check and install the tools in manifests/tools.json for this OS, then print one summary table.

Usage: python preflight.py [--check] [--out results.json] [--skip name ...]
  --check   look only, install nothing (CI and the first look in /kit-setup)
  --out     also write the results as JSON for /kit-setup to read

Silent and idempotent: a tool that passes its check is left alone. Never elevates; a command that needs admin
rights fails and is reported. Steps only a person can do come back under "human".
"""
import argparse
import glob
import json
import os
import platform
import re
import subprocess
import sys
from pathlib import Path

MAN = Path(__file__).resolve().parent.parent / "manifests" / "tools.json"
OS = "windows" if os.name == "nt" else "macos" if sys.platform == "darwin" else "linux"


def sh(cmd: str, timeout: int = 900) -> tuple[int, str]:
    """Run a shell command; (exit code, combined output). Never raises."""
    try:
        p = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout,
                           encoding="utf-8", errors="replace")
        return p.returncode, (p.stdout + p.stderr).strip()
    except subprocess.TimeoutExpired:
        return 124, f"timed out after {timeout}s"
    except OSError as e:
        return 127, str(e)


def version_ok(output: str, minimum: str | None) -> bool:
    if not minimum:
        return True
    m = re.search(r"(\d+)(?:\.(\d+))?", output)
    if not m:
        return False
    have = (int(m.group(1)), int(m.group(2) or 0))
    want = tuple(int(x) for x in (minimum.split(".") + ["0"])[:2])
    return have >= want


def pick(tool: dict, key: str) -> str | None:
    """The tool's check or install command for this OS."""
    if key == "check":
        return tool.get(f"check_{OS}") or tool.get("check")
    return tool.get(OS) or tool.get("all")


def check(tool: dict) -> tuple[bool, str]:
    cmd = pick(tool, "check")
    if not cmd:
        return False, "no check for this OS"
    code, out = sh(cmd, timeout=60)
    lines = [ln for ln in out.splitlines() if ln.strip() and not ln.startswith(("Name ", "-"))]
    first = lines[-1] if cmd.startswith("winget list") and lines else (lines[0] if lines else "")
    return code == 0 and version_ok(out, tool.get("min")), first[:80]


def drive_candidates() -> list[str]:
    """Likely Google Drive 'My Drive' folders (Mirror or Stream mode)."""
    home = Path.home()
    pats = [str(home / "Library/CloudStorage/GoogleDrive-*/My Drive")] if OS == "macos" else [
        "G:/My Drive", "C:/GoogleDrive", str(home / "My Drive"), str(home / "Google Drive"),
        str(home / "GoogleDrive"), "*:/My Drive"]
    out = []
    for p in pats:
        out += [g.replace("\\", "/") for g in glob.glob(p) if Path(g).is_dir()]
    return sorted(set(out))


def chrome_present() -> bool:
    if OS == "macos":
        return Path("/Applications/Google Chrome.app").exists()
    roots = [os.environ.get(v, "") for v in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")]
    return any(Path(r, "Google/Chrome/Application/chrome.exe").exists() for r in roots if r)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--out")
    ap.add_argument("--skip", nargs="*", default=[])
    a = ap.parse_args()
    man = json.loads(MAN.read_text(encoding="utf-8"))
    rows, human = [], []

    for tool in man["tools"]:
        name = tool["name"]
        if name in a.skip:
            rows.append((name, "skipped", ""))
            continue
        ok, info = check(tool)
        if ok:
            rows.append((name, "present", info))
            continue
        install = pick(tool, "install")
        if a.check or not install:
            rows.append((name, "missing", info if not install else f"would run: {install}"))
            continue
        code, out = sh(install)
        ok, info = check(tool)
        rows.append((name, "installed" if ok else "failed", info if ok else (out.splitlines() or [""])[-1][:80]))
        if ok and tool.get("then"):
            if "human step" in tool["then"]:
                human.append(f"{name}: {tool['then'].replace(' (human step)', '')}")
            else:
                sh(tool["then"])

    py = man["python_packages"]
    py_cmd = f'"{sys.executable}" -m pip install --user --quiet ' + " ".join(py["packages"])
    if a.check:
        code, out = sh(f'"{sys.executable}" -m pip show ' + " ".join(p.split("==")[0] for p in py["packages"]), 60)
        rows.append(("python packages", "present" if code == 0 else "missing", ""))
    else:
        code, out = sh(py_cmd)
        rows.append(("python packages", "installed" if code == 0 else "failed", "" if code == 0 else out[-80:]))
        if code == 0:
            code, out = sh(f'"{sys.executable}" -m playwright install chromium')
            rows.append(("playwright chromium", "installed" if code == 0 else "failed", "" if code == 0 else out[-80:]))

    drives = drive_candidates()
    if not drives:
        human.append("Google Drive: install, sign in, Preferences > My Drive syncing options > Mirror files")
    if not chrome_present():
        human.append("Google Chrome: install it (needed for Claude in Chrome)")
    human.append("Claude in Chrome extension: install from the Chrome Web Store and sign in")
    human.append("claude.ai connectors: turn on Gmail and Google Calendar (Settings > Connectors)")

    w = max(len(r[0]) for r in rows)
    print(f"{'item'.ljust(w)}  status     note")
    for name, status, note in rows:
        print(f"{name.ljust(w)}  {status.ljust(9)}  {note}")
    print(f"\nOS: {OS} {platform.release()}, Python {platform.python_version()}")
    print("Drive folders: " + (", ".join(drives) if drives else "none found"))
    if human:
        print("Human steps:\n- " + "\n- ".join(human))

    result = {"os": OS, "python": sys.executable, "rows": [dict(zip(("name", "status", "note"), r)) for r in rows],
              "drive_candidates": drives, "chrome": chrome_present(), "human": human,
              "failed": [r[0] for r in rows if r[1] == "failed"]}
    if a.out:
        Path(a.out).write_text(json.dumps(result, indent=1), encoding="utf-8")
    return 1 if result["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
