"""Crawls one site, politely, and keeps what the audit needs."""

from __future__ import annotations

import re
import secrets
import xml.etree.ElementTree as ET
from collections import deque
from dataclasses import dataclass, field

from .fetch import AGENT_TOKEN, Fetcher, Visit, clean_url, origin
from .page import Page, parse_page
from .robots import Robots

MAX_SITEMAPS = 50
MAX_DELAY = 30.0


@dataclass
class Crawl:
    start: str
    site: str
    robots: Robots
    visits: dict[str, Visit] = field(default_factory=dict)
    pages: dict[str, Page] = field(default_factory=dict)
    linked_from: dict[str, set[str]] = field(default_factory=dict)
    sitemap_urls: list[str] = field(default_factory=list)
    sitemap_problems: list[str] = field(default_factory=list)
    blocked: set[str] = field(default_factory=set)
    missing_probe: Visit | None = None
    complete: bool = True
    stopped: str = ""
    requests: int = 0


def _sitemap_urls(fetcher: Fetcher, crawl: Crawl) -> None:
    """Reads sitemaps named in robots.txt, or /sitemap.xml when none is named."""
    declared = [u for s in crawl.robots.sitemaps if (u := clean_url(s, crawl.site))]
    queue = deque(declared or [f"{crawl.site}/sitemap.xml"])
    read: set[str] = set()
    found: dict[str, None] = {}
    elsewhere = 0
    while queue and len(read) < MAX_SITEMAPS:
        url = queue.popleft()
        if url in read:
            continue
        read.add(url)
        response = fetcher.visit(url).final
        if response.status != 200:
            if declared or response.status not in (404, 410):
                crawl.sitemap_problems.append(f"{url} returned {response.status or 'no answer'}")
            continue
        if re.search(rb"<!DOCTYPE|<!ENTITY", response.body[:4096], re.IGNORECASE):
            crawl.sitemap_problems.append(f"{url} is not a plain XML sitemap")
            continue
        try:
            root = ET.fromstring(response.body)
        except ET.ParseError as exc:
            crawl.sitemap_problems.append(f"{url} is not valid XML ({exc})")
            continue
        index = root.tag.endswith("sitemapindex")
        for item in root:
            loc = next((c.text for c in item if c.tag.rsplit("}", 1)[-1] == "loc" and c.text), None)
            target = clean_url(loc) if loc else None
            if target and index:
                queue.append(target)
            elif target and origin(target) == crawl.site:
                found[target] = None
            elif target:
                elsewhere += 1
    if queue:
        crawl.sitemap_problems.append(f"Only the first {MAX_SITEMAPS} sitemap files were read")
    if elsewhere:
        crawl.sitemap_problems.append(
            f"{elsewhere} sitemap URL(s) are not on {crawl.site} and were not checked"
        )
    crawl.sitemap_urls = list(found)


def crawl_site(start: str, max_pages: int = 200, delay: float = 0.5, fetcher: Fetcher | None = None) -> Crawl:
    url = clean_url(start if "://" in start else f"https://{start}")
    if url is None:
        raise ValueError(f"Not a web address: {start}")
    fetcher = fetcher or Fetcher(delay)
    first = fetcher.visit(url)
    if first.final.status == 0:
        raise ValueError(f"No answer from {url}: {first.final.error}")
    url = first.final.url
    site = origin(url)
    reply = fetcher.visit(f"{site}/robots.txt").final
    crawl = Crawl(url, site, Robots(reply.body.decode("utf-8", "replace"), reply.status))
    if crawl.robots.unavailable:
        # Search engines hold off here, and so does this crawler.
        crawl.complete = False
        crawl.requests = fetcher.requests
        return crawl
    # Without the start page there is nothing to judge, and "no problems" would be false comfort.
    if not crawl.robots.allowed(AGENT_TOKEN, url):
        raise ValueError(f"robots.txt does not let this tool read {url}")
    if first.loop or first.final.status != 200:
        raise ValueError(f"The start page {url} returned {first.final.status}, so nothing could be checked.")
    if not first.final.is_html:
        raise ValueError(f"The start page {url} is not an HTML page.")
    fetcher.delay = min(MAX_DELAY, max(fetcher.delay, crawl.robots.crawl_delay(AGENT_TOKEN)))
    _sitemap_urls(fetcher, crawl)

    queue = deque([url, *crawl.sitemap_urls])
    queued = set(queue)

    def add(target: str) -> None:
        if target not in queued and origin(target) == site:
            queued.add(target)
            queue.append(target)

    while queue:
        if len(crawl.visits) >= max_pages:
            crawl.complete = False
            break
        target = queue.popleft()
        if target in crawl.visits:
            continue
        if not crawl.robots.allowed(AGENT_TOKEN, target):
            crawl.blocked.add(target)
            continue
        visit = fetcher.visit(target, site)
        crawl.visits[target] = visit
        final = visit.final
        if final.status == 429:
            crawl.stopped = "The server asked for fewer requests (429), so the crawl stopped."
            crawl.complete = False
            break
        if (
            visit.loop
            or visit.left_site
            or final.status != 200
            or not final.is_html
            or final.url in crawl.pages
        ):
            continue
        page = parse_page(final)
        crawl.pages[final.url] = page
        crawl.visits.setdefault(final.url, Visit(final.url, [(final.url, 200)], final))
        for link in page.links:
            if origin(link) == site and link != final.url:
                crawl.linked_from.setdefault(link, set()).add(final.url)
                add(link)
        for canonical in page.canonicals:
            add(canonical)
        final.body = b""

    probe = f"{site}/seo-outcomes-missing-{secrets.token_hex(6)}"
    if not crawl.stopped and crawl.robots.allowed(AGENT_TOKEN, probe):
        crawl.missing_probe = fetcher.visit(probe, site)
    crawl.requests = fetcher.requests
    return crawl
