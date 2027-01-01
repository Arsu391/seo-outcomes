"""Small, polite HTTP client built on urllib. Redirects are followed by hand so each hop is recorded."""

from __future__ import annotations

import time
import urllib.error
import urllib.request
import zlib
from dataclasses import dataclass, field
from urllib.parse import quote, urldefrag, urljoin, urlsplit, urlunsplit

from . import __version__

AGENT_TOKEN = "seo-outcomes"
USER_AGENT = (
    f"Mozilla/5.0 (compatible; {AGENT_TOKEN}/{__version__}; +https://github.com/Arsu391/seo-outcomes)"
)
MAX_BODY = 5 * 1024 * 1024
MAX_HOPS = 10
LOOPBACK = {"127.0.0.1", "localhost", "::1"}


def clean_url(url: str, base: str | None = None) -> str | None:
    """Absolute http(s) URL without a fragment, or None when the value is not a web address."""
    try:
        full = urldefrag(urljoin(base, url.strip()) if base else url.strip())[0]
        parts = urlsplit(full)
        if parts.scheme not in ("http", "https") or not parts.hostname:
            return None
        host = parts.hostname.lower()
        host = f"[{host}]" if ":" in host else host
        default = {"http": 80, "https": 443}[parts.scheme]
        netloc = host if parts.port in (None, default) else f"{host}:{parts.port}"
    except ValueError:
        return None
    path = quote(parts.path or "/", safe="/%:@!$&'()*+,;=~-._")
    return urlunsplit((parts.scheme, netloc, path, quote(parts.query, safe="/%:@!$&'()*+,;=~-._?"), ""))


def origin(url: str) -> str:
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc}"


@dataclass
class Response:
    url: str
    status: int  # 0 = no answer
    headers: list[tuple[str, str]] = field(default_factory=list)
    body: bytes = b""
    error: str = ""

    def header(self, name: str) -> str:
        return next((v for k, v in self.headers if k.lower() == name.lower()), "")

    def header_all(self, name: str) -> list[str]:
        return [v for k, v in self.headers if k.lower() == name.lower()]

    @property
    def is_html(self) -> bool:
        return self.header("content-type").split(";")[0].strip().lower() in (
            "text/html",
            "application/xhtml+xml",
        )


@dataclass
class Visit:
    """What happened when a URL was requested: every hop, then the last response."""

    url: str
    hops: list[tuple[str, int]]
    final: Response
    loop: bool = False
    left_site: bool = False

    @property
    def redirects(self) -> int:
        return len(self.hops) - 1


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def _inflate(data: bytes) -> bytes:
    unpacker = zlib.decompressobj(zlib.MAX_WBITS | 32)
    try:
        return unpacker.decompress(data, MAX_BODY)
    except zlib.error:
        return b""


class Fetcher:
    def __init__(self, delay: float = 0.5, timeout: float = 20.0):
        self.delay = delay
        self.timeout = timeout
        self.requests = 0
        self._last = 0.0
        self._web = urllib.request.build_opener(_NoRedirect)
        # A proxy cannot reach this computer's own test server, so loopback addresses go direct.
        self._local = urllib.request.build_opener(_NoRedirect, urllib.request.ProxyHandler({}))

    def get(self, url: str) -> Response:
        wait = self.delay - (time.monotonic() - self._last)
        if wait > 0:
            time.sleep(wait)
        self.requests += 1
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept-Encoding": "gzip"})
        opener = self._local if urlsplit(url).hostname in LOOPBACK else self._web
        try:
            try:
                reply = opener.open(request, timeout=self.timeout)
            except urllib.error.HTTPError as exc:
                reply = exc
            with reply:
                body = reply.read(MAX_BODY)
                headers = list(reply.headers.items())
                status = reply.status if hasattr(reply, "status") else reply.code
            response = Response(url, status, headers, body)
            if body[:2] == b"\x1f\x8b":
                response.body = _inflate(body)
            return response
        except (urllib.error.URLError, OSError, ValueError) as exc:
            return Response(url, 0, error=str(getattr(exc, "reason", exc))[:200])
        finally:
            self._last = time.monotonic()

    def visit(self, url: str, site: str | None = None) -> Visit:
        """Request a URL and follow redirects. Stops at the edge of `site` (an origin) when given."""
        hops: list[tuple[str, int]] = []
        seen: set[str] = set()
        current = url
        while True:
            response = self.get(current)
            hops.append((current, response.status))
            seen.add(current)
            target = clean_url(response.header("location"), current) if 300 <= response.status < 400 else None
            if target is None:
                return Visit(url, hops, response)
            if target in seen or len(hops) > MAX_HOPS:
                return Visit(url, hops, response, loop=True)
            if site is not None and origin(target) != site:
                return Visit(url, hops, response, left_site=True)
            current = target
