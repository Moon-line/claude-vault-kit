import time

from jobscan.adapters import http


class Trickle:
    """A response that drips one byte every 50 ms, forever."""
    status, url = 200, "https://slow/x"

    class headers:
        @staticmethod
        def get_content_charset():
            return "utf-8"

    def read1(self, n=-1):
        time.sleep(0.05)
        return b"a"

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_fetch_has_total_deadline(monkeypatch):
    monkeypatch.setattr(http.urllib.request, "urlopen", lambda req, timeout: Trickle())
    monkeypatch.setattr(http, "DELAY", 0)
    t = time.monotonic()
    status, final, body = http.fetch("https://slow/x", deadline=0.5)
    assert time.monotonic() - t < 2 and status == 200 and 0 < len(body) < 50
