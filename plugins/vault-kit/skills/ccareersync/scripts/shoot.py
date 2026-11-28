"""Screenshot a page at desktop and mobile width and list console errors and horizontal overflow.

Usage: shoot.py <html-file-or-url> <outdir> [--full]
Writes <outdir>/desktop.png and <outdir>/mobile.png; prints one line per problem, or "clean".
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).parent))
from _browser import launch  # noqa: E402

target, outdir = sys.argv[1], Path(sys.argv[2])
full = "--full" in sys.argv
url = target if target.startswith(("http://", "https://")) else Path(target).resolve().as_uri()
outdir.mkdir(parents=True, exist_ok=True)
problems = []
with sync_playwright() as p:
    b = launch(p)
    for name, vp in (("desktop", {"width": 1440, "height": 900}), ("mobile", {"width": 390, "height": 844})):
        pg = b.new_page(viewport=vp, device_scale_factor=2 if name == "mobile" else 1)
        pg.on("console", lambda m, n=name: m.type == "error" and problems.append(f"{n} console: {m.text}"))
        pg.on("pageerror", lambda e, n=name: problems.append(f"{n} error: {e}"))
        pg.goto(url)
        pg.wait_for_timeout(1500)
        over = pg.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        if over > 1:
            problems.append(f"{name} overflow: page {over}px wider than viewport")
        pg.screenshot(path=str(outdir / f"{name}.png"), full_page=full)
        pg.close()
    b.close()
print("\n".join(problems) if problems else "clean")
