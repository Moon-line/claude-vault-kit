"""Render an HTML page to a 1200x627 link-preview image. Usage: og.py <html> <png>"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).parent))
from _browser import launch  # noqa: E402

src, out = Path(sys.argv[1]).resolve().as_uri(), sys.argv[2]
with sync_playwright() as p:
    b = launch(p)
    pg = b.new_page(viewport={"width": 1200, "height": 627}, device_scale_factor=1)
    pg.goto(src)
    pg.wait_for_timeout(2500)
    pg.screenshot(path=out)
    b.close()
