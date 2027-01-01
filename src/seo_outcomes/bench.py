"""Serves the test sites and scores any audit tool against the answer key."""

from __future__ import annotations

import threading
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from .audit import find
from .benchsites import CORRECT, FAULTS, SITES
from .crawl import crawl_site
from .fetch import Fetcher
from .rules import rules


def _handler(site):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def do_GET(self):
            reply = site(self.path, f"http://{self.headers.get('Host', 'localhost')}")
            body = reply.body.encode()
            self.send_response(reply.status)
            self.send_header("Content-Type", reply.type)
            self.send_header("Content-Length", str(len(body)))
            for name, value in reply.headers.items():
                self.send_header(name, value)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        do_HEAD = do_GET

        def log_message(self, *args):
            pass

    return Handler


@contextmanager
def serve(first_port: int = 0) -> Iterator[dict[str, str]]:
    """Runs every test site on this computer only, and yields {site name: address}."""
    servers = []
    try:
        for offset, (name, site) in enumerate(SITES.items()):
            port = first_port + offset if first_port else 0
            server = ThreadingHTTPServer(("127.0.0.1", port), _handler(site))
            threading.Thread(target=server.serve_forever, daemon=True).start()
            servers.append((name, server))
        yield {name: f"http://127.0.0.1:{s.server_address[1]}" for name, s in servers}
    finally:
        for _, server in servers:
            server.shutdown()
            server.server_close()


def run_own_audit() -> list[dict]:
    found = []
    with serve() as addresses:
        for name, address in addresses.items():
            findings, _ = find(crawl_site(address, fetcher=Fetcher(delay=0)))
            found += [{"site": name, "rule": f.rule, "url": f.url} for f in findings]
    return found


def _path(url: str) -> str:
    parts = urlsplit(url)
    return (parts.path or "/") + (f"?{parts.query}" if parts.query else "")


def score(findings: Iterable[dict], names: dict[str, str] | None = None) -> dict:
    """Compares findings with the answer key.

    Each finding needs `site`, `rule` and `url`. `names` translates another tool's rule names.
    Names outside the answer key are counted as `outside` and never as mistakes.
    """
    faults = set(FAULTS)
    correct = {(site, rule, path): why for site, rule, path, why in CORRECT}
    known = set(rules()) | {rule for _, rule, _, _ in CORRECT}
    reported, outside = set(), 0
    for item in findings:
        if item["site"] not in SITES:
            raise ValueError(f"Unknown test site: {item['site']}")
        rule = (names or {}).get(item["rule"], item["rule"])
        if rule in known:
            reported.add((item["site"], rule, _path(item["url"])))
        else:
            outside += 1
    hit = reported & faults
    false = reported - faults
    return {
        "faults": len(faults),
        "found": len(hit),
        "missed": [list(f) for f in FAULTS if f not in hit],
        "false_alarms": [[*f, correct.get(f, "Not a planted fault")] for f in sorted(false)],
        "correct_setups": len(CORRECT),
        "correct_setups_flagged": len(false & set(correct)),
        "recall": len(hit) / len(faults),
        "precision": len(hit) / len(reported) if reported else None,
        "outside": outside,
    }
