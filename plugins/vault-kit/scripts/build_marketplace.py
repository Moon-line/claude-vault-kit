"""Write .claude-plugin/marketplace.json at the repo root from manifests/plugins.json plus the kit itself.

Usage: python build_marketplace.py [--check]
  --check   exit 1 if the file on disk differs from what would be written (CI)

Every external plugin keeps its pinned `source` (url or git-subdir + sha), so `/plugin install <name>@claude-vault-kit`
always installs the commit the kit was tested with.
"""
import argparse
import json
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
ROOT = KIT.parent.parent
OUT = ROOT / ".claude-plugin" / "marketplace.json"
REPO = "https://github.com/Moon-line/claude-vault-kit"
CATEGORY = {"superpowers": "development", "ui-ux-pro-max": "design", "diagram-design": "design", "animate": "design",
            "desktop-commander": "productivity", "pdf-viewer": "productivity", "data": "productivity",
            "productivity": "productivity", "obsidian": "productivity", "motionsites-web-builder": "design"}


def build() -> dict:
    kit = json.loads((KIT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    entries = [{
        "name": kit["name"],
        "description": kit["description"],
        "source": "./plugins/vault-kit",
        "category": "productivity",
        "homepage": REPO,
    }]
    for p in json.loads((KIT / "manifests" / "plugins.json").read_text(encoding="utf-8"))["plugins"]:
        url = p["source"]["url"].removesuffix(".git")
        entries.append({
            "name": p["name"],
            "description": p["why"][0].upper() + p["why"][1:] + ("" if p["why"].endswith(".") else "."),
            "source": p["source"],
            "category": CATEGORY.get(p["name"], "productivity"),
            "homepage": url + (f"/tree/{p['source']['sha']}/{p['source']['path']}" if p["source"].get("path") else ""),
        })
    return {
        "$schema": "https://anthropic.com/claude-code/marketplace.schema.json",
        "name": "claude-vault-kit",
        "description": "Portable Claude Code setup: Obsidian vault on Google Drive, interview-built profile, CV, LinkedIn, "
                       "personal site and weekly job scan, plus the pinned plugins it relies on.",
        "owner": {"name": "Moon-line"},
        "plugins": entries,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    text = json.dumps(build(), indent=2, ensure_ascii=False) + "\n"
    current = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
    if a.check:
        if current != text:
            print(f"{OUT} is out of date: run python plugins/vault-kit/scripts/build_marketplace.py")
            return 1
        print("marketplace.json up to date")
        return 0
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {OUT.relative_to(ROOT)}: {len(build()['plugins'])} plugins")
    return 0


if __name__ == "__main__":
    sys.exit(main())
