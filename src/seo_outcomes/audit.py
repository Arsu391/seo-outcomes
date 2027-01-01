"""Turns a crawl into findings. Every finding names a rule from data/rules.toml and carries its evidence."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict, dataclass

from . import __version__
from .crawl import Crawl
from .rules import SEVERITIES, rules

# These answers depend on who is asking or when, so they are listed as unverified and not as broken.
UNCERTAIN = {0, 401, 403, 429, 503}
AI_SEARCH_BOTS = ("OAI-SearchBot", "Claude-SearchBot", "PerplexityBot")


@dataclass(frozen=True)
class Finding:
    rule: str
    url: str
    evidence: str


def _some(items, limit: int = 3) -> str:
    items = sorted(items)
    extra = len(items) - limit
    return ", ".join(items[:limit]) + (f" and {extra} more" if extra > 0 else "")


def _chain(hops) -> str:
    return " -> ".join(f"{url} ({status or 'no answer'})" for url, status in hops)


def find(crawl: Crawl) -> tuple[list[Finding], list[str]]:
    """Returns the findings, and the URLs that could not be judged."""
    found: list[Finding] = []
    unverified: dict[str, None] = {}
    robots = crawl.robots

    if robots.unavailable:
        status = robots.status or "no answer"
        return [Finding("robots-unavailable", f"{crawl.site}/robots.txt", f"Status: {status}")], []

    def doubt(url: str, why: str) -> None:
        unverified[f"{url} ({why})"] = None

    def broken(url: str) -> bool:
        visit = crawl.visits.get(url)
        if visit is None or visit.loop or visit.left_site:
            return False
        if visit.final.status in UNCERTAIN:
            doubt(url, f"returned {visit.final.status or 'no answer'}")
            return False
        return visit.final.status >= 400

    listed = set(crawl.sitemap_urls)

    # Links
    for url, linking in crawl.linked_from.items():
        visit = crawl.visits.get(url)
        if visit is None:
            continue
        if visit.loop:
            found.append(Finding("redirect-loop", url, _chain(visit.hops[:4])))
        elif broken(url):
            found.append(
                Finding("broken-link", url, f"Returned {visit.final.status}. Linked from {_some(linking)}")
            )
        elif visit.redirects > 1:
            found.append(
                Finding("redirect-chain", url, f"{_chain(visit.hops)}. Linked from {_some(linking)}")
            )

    # Sitemap
    for url in crawl.sitemap_urls:
        visit = crawl.visits.get(url)
        if not robots.allowed("Googlebot", url):
            found.append(
                Finding("sitemap-url-blocked", url, "Listed in the sitemap, disallowed for Googlebot")
            )
        if visit is None:
            continue
        if visit.loop or visit.redirects or visit.left_site or broken(url):
            found.append(Finding("sitemap-url-error", url, _chain(visit.hops[:4])))
        page = crawl.pages.get(url)
        if page and not visit.redirects and page.noindex:
            found.append(Finding("noindex-in-sitemap", url, f"noindex found in the {page.noindex}"))

    if crawl.complete:
        reached = {crawl.start}
        for target, linking in crawl.linked_from.items():
            visit = crawl.visits.get(target)
            final = visit.final.url if visit else target
            if linking - {final}:
                reached |= {target, final}
                page = crawl.pages.get(final)
                if page and len(page.canonicals) == 1:
                    reached.add(page.canonicals[0])
        for url in crawl.sitemap_urls:
            if url in crawl.pages and url not in reached and not crawl.pages[url].noindex:
                found.append(
                    Finding("orphan-page", url, "In the sitemap, but no crawled page links to it in its HTML")
                )

    # Pages
    titles: dict[str, list[str]] = defaultdict(list)
    blocked_files: dict[str, set[str]] = defaultdict(set)
    for url, page in crawl.pages.items():
        canonical = page.canonicals[0] if len(page.canonicals) == 1 else None
        own_page = canonical in (None, url)
        if len(page.canonicals) > 1:
            found.append(Finding("canonical-conflict", url, f"Names {' and '.join(page.canonicals)}"))
        for target in page.canonicals:
            if target in crawl.blocked:
                doubt(target, "canonical target blocked by robots.txt")
            elif target in crawl.visits and (crawl.visits[target].loop or broken(target)):
                status = crawl.visits[target].final.status
                found.append(Finding("canonical-target-error", url, f"Canonical {target} returned {status}"))
        if not page.title:
            found.append(Finding("title-missing", url, "No title text in the HTML"))
        elif own_page and not page.noindex:
            titles[page.title.casefold()].append(url)
        for error in page.jsonld_errors:
            found.append(Finding("jsonld-invalid", url, error))
        if page.images_without_alt:
            count = len(page.images_without_alt)
            found.append(
                Finding("image-alt-missing", url, f"{count} without alt: {_some(page.images_without_alt)}")
            )
        for resource in page.resources:
            if resource.startswith(crawl.site + "/") and not robots.allowed("Googlebot", resource):
                blocked_files[resource].add(url)

    for urls in titles.values():
        if len(urls) > 1:
            for url in urls:
                others = _some(u for u in urls if u != url)
                found.append(
                    Finding("title-duplicate", url, f'"{crawl.pages[url].title}" is also used on {others}')
                )
    for resource, users in blocked_files.items():
        found.append(Finding("resources-blocked", resource, f"Used by {_some(users)}"))

    # Whole site
    probe = crawl.missing_probe
    if probe and not probe.loop and not probe.left_site and 200 <= probe.final.status < 300:
        found.append(
            Finding("soft-404", f"{crawl.site}/", f"A made-up address answered: {_chain(probe.hops)}")
        )
    shut_out = [bot for bot in AI_SEARCH_BOTS if not robots.allowed(bot, f"{crawl.site}/")]
    if shut_out:
        found.append(
            Finding("ai-search-bot-blocked", f"{crawl.site}/robots.txt", f"Blocked: {', '.join(shut_out)}")
        )
    for url in crawl.blocked & (listed | set(crawl.linked_from)):
        doubt(url, "robots.txt does not let this tool read it")

    order = {name: i for i, name in enumerate(SEVERITIES)}
    registry = rules()
    found.sort(key=lambda f: (order[registry[f.rule]["severity"]], f.rule, f.url))
    return found, [*([crawl.stopped] if crawl.stopped else []), *sorted(unverified)]


def report_data(crawl: Crawl) -> dict:
    findings, unverified = find(crawl)
    registry = rules()
    return {
        "format": 1,
        "tool": "seo-outcomes",
        "version": __version__,
        "start": crawl.start,
        "pages_read": len(crawl.pages),
        "urls_requested": len(crawl.visits),
        "complete": crawl.complete,
        "findings": [
            {**asdict(f), "severity": registry[f.rule]["severity"], "kind": registry[f.rule]["kind"]}
            for f in findings
        ],
        "unverified": unverified,
        "sitemap_problems": crawl.sitemap_problems,
    }
