"""Reads the parts of an HTML page that the audit needs, from the HTML as served. Scripts are not run."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from html.parser import HTMLParser

from .fetch import Response, clean_url

_BOT = re.compile(r"^\s*([a-z0-9_-]+)\s*:\s*(.*)$", re.IGNORECASE)
_NOT_BOTS = {"max-snippet", "max-image-preview", "max-video-preview", "unavailable_after"}


@dataclass
class Page:
    url: str
    title: str | None = None
    canonicals: list[str] = field(default_factory=list)
    noindex: str = ""  # where the noindex was found, or empty
    links: list[str] = field(default_factory=list)
    images_without_alt: list[str] = field(default_factory=list)
    resources: list[str] = field(default_factory=list)
    jsonld_errors: list[str] = field(default_factory=list)


class _Parser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.base: str | None = None
        self.title: str | None = None
        self.meta_robots: list[tuple[str, str]] = []
        self.canonicals: list[str] = []
        self.links: list[str] = []
        self.images: list[str] = []
        self.resources: list[str] = []
        self.jsonld: list[str] = []
        self._title: list[str] | None = None
        self._jsonld: list[str] | None = None
        self._svg = 0
        self._template = 0

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in reversed(attrs)}
        if tag == "svg":
            self._svg += 1
        elif tag == "template":
            self._template += 1
        if self._template:
            return
        rel = a.get("rel", "").lower().split()
        if tag == "title" and not self._svg and self.title is None:
            self._title = []
        elif tag == "base" and self.base is None and a.get("href"):
            self.base = a["href"]
        elif tag == "meta" and a.get("name", "").lower() in ("robots", "googlebot"):
            self.meta_robots.append((a["name"].lower(), a.get("content", "").lower()))
        elif tag == "link" and a.get("href"):
            if "canonical" in rel:
                self.canonicals.append(a["href"])
            if "stylesheet" in rel:
                self.resources.append(a["href"])
        elif tag == "a" and "href" in a:
            self.links.append(a["href"])
        elif tag == "img" and "alt" not in a:
            self.images.append(a.get("src") or a.get("data-src") or "(no src)")
        elif tag == "script":
            if a.get("src"):
                self.resources.append(a["src"])
            if a.get("type", "").split(";")[0].strip().lower() == "application/ld+json":
                self._jsonld = []

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag in ("svg", "template"):
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag == "svg":
            self._svg = max(0, self._svg - 1)
        elif tag == "template":
            self._template = max(0, self._template - 1)
        elif tag == "title" and self._title is not None:
            self.title = " ".join("".join(self._title).split())
            self._title = None
        elif tag == "script" and self._jsonld is not None:
            self.jsonld.append("".join(self._jsonld))
            self._jsonld = None

    def handle_data(self, data):
        if self._title is not None:
            self._title.append(data)
        if self._jsonld is not None:
            self._jsonld.append(data)


def _decode(response: Response) -> str:
    found = re.search(r"charset=[\"']?([\w-]+)", response.header("content-type"), re.IGNORECASE)
    if not found:
        head = response.body[:2048].decode("ascii", "replace")
        found = re.search(r"<meta[^>]+charset=[\"']?([\w-]+)", head, re.IGNORECASE)
    try:
        return response.body.decode(found.group(1) if found else "utf-8", "replace")
    except LookupError:
        return response.body.decode("utf-8", "replace")


def _blocks_index(directives: str) -> bool:
    return bool({"noindex", "none"} & {d.strip() for d in directives.lower().split(",")})


def header_noindex(response: Response) -> bool:
    """X-Robots-Tag can name one crawler. Only rules for every crawler or for Googlebot count here."""
    for value in response.header_all("x-robots-tag"):
        named = _BOT.match(value)
        if named and named.group(1).lower() not in _NOT_BOTS:
            if named.group(1).lower() == "googlebot" and _blocks_index(named.group(2)):
                return True
        elif _blocks_index(value):
            return True
    return False


def parse_page(response: Response) -> Page:
    parser = _Parser()
    parser.feed(_decode(response))
    parser.close()
    base = clean_url(parser.base, response.url) if parser.base else response.url
    base = base or response.url
    page = Page(response.url, title=parser.title or None)
    for value in response.header_all("link"):
        for target, params in re.findall(r"<([^>]*)>([^,<]*)", value):
            if re.search(r"rel\s*=\s*\"?[^\";]*\bcanonical\b", params, re.IGNORECASE):
                parser.canonicals.append(target)
    page.canonicals = list(dict.fromkeys(u for c in parser.canonicals if (u := clean_url(c, base))))
    page.links = list(dict.fromkeys(u for h in parser.links if (u := clean_url(h, base))))
    page.resources = list(dict.fromkeys(u for r in parser.resources if (u := clean_url(r, base))))
    page.images_without_alt = list(dict.fromkeys(parser.images))
    if any(_blocks_index(content) for _, content in parser.meta_robots):
        page.noindex = "robots meta tag"
    elif header_noindex(response):
        page.noindex = "X-Robots-Tag header"
    for block in parser.jsonld:
        try:
            json.loads(block, strict=False)
        except ValueError as exc:
            page.jsonld_errors.append(str(exc))
    return page
