"""Copy the kit's vault template into a vault folder, filling the {{UPPERCASE}} tokens.

Usage: python make_vault.py <vault_root> --config ~/.claude/vault-kit.json [--dry-run]

Never overwrites: the vault is user-owned, so a file that already exists is skipped and reported.
Lower-case tokens ({{date}}, {{title}}) are Obsidian template variables and are left alone.
Prints one line per file (created / skipped) and exits 1 if any token is left unfilled.
"""
import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

TEMPLATE = Path(__file__).resolve().parent.parent / "vault-template"
TOKEN = re.compile(r"\{\{([A-Z_]+)\}\}")


def today(tz: str) -> str:
    """Date in the user's timezone. Stock Windows Python has no tz database (needs `tzdata`): use local date."""
    try:
        return datetime.now(ZoneInfo(tz)).date().isoformat()
    except (ZoneInfoNotFoundError, ValueError):
        return datetime.now().date().isoformat()


def tokens(cfg: dict) -> dict[str, str]:
    tz = cfg.get("timezone") or "UTC"
    return {
        "FULL_NAME": cfg.get("full_name", ""),
        "NICKNAME": cfg.get("nickname") or cfg.get("full_name", "").split(" ")[0],
        "VAULT_ROOT": str(Path(cfg["vault_root"])).replace("\\", "/"),
        "EMPLOYER": cfg.get("employer") or "_pending employer_",
        "DOMAIN": (cfg.get("site") or {}).get("domain") or "_pending site address_",
        "TIMEZONE": tz,
        "DATE": today(tz),
    }


def render(text: str, values: dict[str, str]) -> tuple[str, set[str]]:
    missing = set()

    def sub(m):
        if m.group(1) in values and values[m.group(1)]:
            return values[m.group(1)]
        missing.add(m.group(1))
        return m.group(0)
    return TOKEN.sub(sub, text), missing


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("vault_root")
    ap.add_argument("--config", required=True)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    cfg = json.loads(Path(a.config).expanduser().read_text(encoding="utf-8"))
    cfg["vault_root"] = a.vault_root
    values, root, missing_all = tokens(cfg), Path(a.vault_root), set()
    for src in sorted(p for p in TEMPLATE.rglob("*") if p.is_file()):
        rel = src.relative_to(TEMPLATE)
        dst = root / rel
        if dst.exists():
            print(f"skipped  {rel} (exists)")
            continue
        if src.suffix in (".md", ".json"):
            text, missing = render(src.read_text(encoding="utf-8"), values)
            missing_all |= missing
        if not a.dry_run:
            dst.parent.mkdir(parents=True, exist_ok=True)
            if src.suffix in (".md", ".json"):
                dst.write_text(text, encoding="utf-8", newline="\n")
            else:
                dst.write_bytes(src.read_bytes())
        print(f"created  {rel}")
    if missing_all:
        print(f"UNFILLED tokens: {sorted(missing_all)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
