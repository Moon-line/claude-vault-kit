"""Shared launcher: installed Chrome first, Playwright's bundled Chromium as fallback."""


def launch(p):
    try:
        return p.chromium.launch(channel="chrome")
    except Exception:
        return p.chromium.launch()
