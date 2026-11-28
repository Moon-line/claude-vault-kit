import html
import re
import time
import urllib.error
import urllib.request
from urllib.parse import urlparse

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
DELAY = 2.0
MAX_BYTES = 5_000_000
CHUNK = 65536
_last: dict[str, float] = {}


def fetch(url: str, timeout: int = 30, deadline: float = 20.0) -> tuple[int, str, str]:
    """GET -> (status, final url, body), browser UA, at least DELAY seconds between hits to the same host.

    `timeout` caps each socket wait; `deadline` caps the whole body read, so a server that trickles bytes
    forever cannot hang the run (it did, 2026-10-20). Bodies stop at MAX_BYTES.
    """
    host = urlparse(url).netloc
    wait = _last.get(host, 0) + DELAY - time.monotonic()
    if wait > 0:
        time.sleep(wait)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            end, chunks, size = time.monotonic() + deadline, [], 0
            while time.monotonic() < end and size < MAX_BYTES:
                chunk = r.read1(CHUNK)  # read1 returns what has arrived; read(n) blocks for n bytes
                if not chunk:
                    break
                chunks.append(chunk)
                size += len(chunk)
            return r.status, r.url, b"".join(chunks).decode(r.headers.get_content_charset() or "utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, url, ""
    finally:
        _last[host] = time.monotonic()


def get(url: str, timeout: int = 30) -> str:
    status, _, body = fetch(url, timeout)
    if status >= 400:
        raise urllib.error.HTTPError(url, status, f"HTTP {status}", None, None)
    return body


def text_of(fragment: str) -> str:
    """HTML fragment -> plain text."""
    s = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", fragment or "", flags=re.S | re.I)
    s = re.sub(r"<br\s*/?>|</p>|</li>|</h\d>|</div>", "\n", s, flags=re.I)
    s = html.unescape(re.sub(r"<[^>]+>", " ", s))
    return re.sub(r"[ \t\xa0]+", " ", re.sub(r"\n\s*\n+", "\n", s)).strip()
