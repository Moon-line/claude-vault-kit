"""Render an HTML file to an A4 PDF. Usage: pdf.py <html> <pdf>"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).parent))
from _browser import launch  # noqa: E402

src, out = Path(sys.argv[1]).resolve().as_uri(), sys.argv[2]
with sync_playwright() as p:
    b = launch(p)
    pg = b.new_page()
    pg.goto(src)
    pg.wait_for_timeout(500)
    pg.pdf(path=out, format="A4", prefer_css_page_size=True, print_background=True)
    b.close()
