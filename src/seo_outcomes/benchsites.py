"""Test sites with planted faults and correct setups, and the answer key for both.

Everything here is invented. Each site is a function that answers a request path, so the same site
behaves identically on every run. Add a fault to a page and to FAULTS in the same change.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from html import escape


@dataclass
class Reply:
    status: int = 200
    body: str = ""
    type: str = "text/html; charset=utf-8"
    headers: dict[str, str] = field(default_factory=dict)


def _page(
    title: str | None, heading: str, body: str = "", head: str = "", nav: tuple[str, ...] = ()
) -> Reply:
    links = " ".join(f'<a href="{path}">{path.strip("/") or "home"}</a>' for path in nav)
    title_tag = f"<title>{escape(title)}</title>" if title else ""
    return Reply(
        body=f'<!doctype html><html lang="en"><head><meta charset="utf-8">{title_tag}{head}</head>'
        f"<body><nav>{links}</nav><main><h1>{escape(heading)}</h1>"
        f"<p>{escape(heading)}: an invented page for testing.</p>{body}</main></body></html>"
    )


def _canonical(url: str) -> str:
    return f'<link rel="canonical" href="{url}">'


def _sitemap(base: str, paths: list[str]) -> Reply:
    urls = "".join(f"<url><loc>{base}{p}</loc></url>" for p in paths)
    body = f'<?xml version="1.0"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>'
    return Reply(body=body, type="application/xml")


def _text(body: str) -> Reply:
    return Reply(body=body, type="text/plain; charset=utf-8")


NOINDEX = '<meta name="robots" content="noindex">'


def workshop(path: str, base: str) -> Reply:
    """A small shop blog with most of the planted faults."""
    nav = ("/", "/pricing/", "/docs/", "/guide-a/", "/guide-b/", "/blog/", "/about/", "/contact/", "/search/")

    def page(title, heading, body="", head="", canonical=True):
        own = _canonical(base + path.split("?")[0]) if canonical else ""
        return _page(title, heading, body, own + head, nav)

    route = path.split("?")[0]
    if route == "/robots.txt":
        return _text(f"User-agent: *\nDisallow: /cart/\nDisallow: /theme/\n\nSitemap: {base}/sitemap.xml\n")
    if route == "/sitemap.xml":
        paths = "/ /pricing/ /docs/ /guide-a/ /guide-b/ /guide-c/ /about/ /contact/ /blog/ /blog/page/2/"
        paths += " /blog/vices/ /blog/clamps/ /blog/saws/ /blog/files/ /orphan-guide/ /retired/ /moved/"
        return _sitemap(base, paths.split())
    if route == "/":
        return page(
            "Workshop tools and guides",
            "Workshop tools and guides",
            '<a href="/old-offer/">Offer</a> <a href="/missing/">Manual</a> '
            '<a href="/guide-c/?from=home">Oil</a> <a href="/members/">Members</a> '
            '<a href="/short/">Guide A</a> <a href="/cart/">Cart</a>',
            '<link rel="stylesheet" href="/theme/site.css">',
        )
    if route == "/pricing/":
        return page("Tool hire prices", "Tool hire prices", head=NOINDEX)
    if route == "/docs/":
        reply = page("Tool safety", "Tool safety")
        reply.headers["X-Robots-Tag"] = "noindex"
        return reply
    if route == "/guide-a/":
        return page("Sharpening guide", "Sharpening chisels")
    if route == "/guide-b/":
        return page("Sharpening guide", "Sharpening plane irons")
    if route == "/guide-c/":
        return page("Oiling a bench", "Oiling a bench")
    if route == "/about/":
        return page(None, "About the workshop")
    if route == "/contact/":
        return page("Contact", "Contact", head=_canonical(f"{base}/contact-us/"), canonical=False)
    if route == "/blog/":
        links = '<a href="/blog/page/2/">Older</a> <a href="/blog/vices/">Vices</a> '
        links += '<a href="/blog/clamps/">Clamps</a>'
        return page("Workshop blog", "Workshop blog", links)
    if route == "/blog/page/2/":
        return page(
            "Workshop blog, page 2",
            "Older",
            '<a href="/blog/saws/">Saws</a> <a href="/blog/files/">Files</a>',
        )
    if route == "/blog/vices/":
        broken = '<script type="application/ld+json">{"@type": "Article", "headline": "Vices",}</script>'
        return page("Choosing a vice", "Choosing a vice", head=broken)
    if route == "/blog/clamps/":
        return page("Clamp types", "Clamp types", head=_canonical(f"{base}/blog/saws/"))
    if route == "/blog/saws/":
        return page("Hand saws", "Hand saws", '<img src="/img/saw.png" width="40" height="40">')
    if route == "/blog/files/":
        decoration = '<img src="/img/line.png" alt="" width="40" height="2"><h1>Care of files</h1>'
        return page("Files and rasps", "Files and rasps", decoration)
    if route == "/orphan-guide/":
        return page("Restoring rusty tools", "Restoring rusty tools")
    if route == "/search/":
        return page("Search", "Search", head='<meta name="robots" content="noindex, follow">')
    redirects = {
        "/old-offer/": "/offer-2025/",
        "/offer-2025/": "/guide-a/",
        "/short/": "/guide-a/",
        "/moved/": "/guide-b/",
    }
    if route in redirects:
        return Reply(301, headers={"Location": redirects[route]})
    if route == "/members/":
        return Reply(403, "<title>Members only</title>")
    if route == "/theme/site.css":
        return Reply(body="body{margin:0}", type="text/css")
    return Reply(404, "<title>Not found</title>")


def softshop(path: str, base: str) -> Reply:
    """A site whose server settings are wrong: soft 404s, a redirect loop and blocked AI search bots."""
    route = path.split("?")[0]
    nav = ("/", "/loop-a/", "/plans/")
    if route == "/robots.txt":
        return _text(
            "User-agent: OAI-SearchBot\nUser-agent: PerplexityBot\nDisallow: /\n\n"
            f"User-agent: *\nDisallow: /private/\n\nSitemap: {base}/sitemap.xml\n"
        )
    if route == "/sitemap.xml":
        return _sitemap(base, ["/", "/plans/", "/private/report/"])
    if route == "/loop-a/":
        return Reply(302, headers={"Location": "/loop-b/"})
    if route == "/loop-b/":
        return Reply(302, headers={"Location": "/loop-a/"})
    if route == "/plans/":
        return _page("Plans", "Plans", nav=nav)
    if route == "/":
        return _page("Soft shop", "Soft shop", nav=nav)
    return _page("Soft shop", "Sorry, we could not find that", nav=nav)


def tidy(path: str, base: str) -> Reply:
    """A correct site. Any fault reported here is a false alarm."""
    route = path.split("?")[0]
    nav = ("/", "/notes/", "/notes/page/2/", "/help/")
    if route == "/robots.txt":
        return _text(
            "User-agent: GPTBot\nDisallow: /\n\n"
            "User-agent: *\nDisallow: /notes/drafts/\nAllow: /notes/drafts/open/\n\n"
            f"Sitemap: {base}/sitemap-index.xml\n"
        )
    if route == "/sitemap-index.xml":
        body = f"<sitemapindex><sitemap><loc>{base}/sitemap-1.xml</loc></sitemap></sitemapindex>"
        return Reply(body=body, type="application/xml")
    if route == "/sitemap-1.xml":
        return _sitemap(base, ["/", "/notes/", "/notes/page/2/", "/notes/drafts/open/", "/help/"])
    own = _canonical(base + route)
    data = (
        '<script type="application/ld+json">{"@context": "https://schema.org", "@type": "WebSite"}</script>'
    )
    pages = {
        "/": _page("Tidy notes", "Tidy notes", head=own + data, nav=nav),
        "/notes/": _page("All notes", "All notes", '<a href="/notes/drafts/open/">Open draft</a>', own, nav),
        "/notes/page/2/": _page(
            "All notes, page 2", "More notes", '<a href="/help/?print=1">Print</a>', own, nav
        ),
        "/notes/drafts/open/": _page("Open draft", "Open draft", head=own, nav=nav),
        "/help/": _page("Help", "Help", '<a href="/was-help/">Old help link</a>', own, nav),
    }
    if route in pages:
        return pages[route]
    if route == "/was-help/":
        return Reply(301, headers={"Location": "/help/"})
    return Reply(404, "<title>Not found</title>")


def down(path: str, base: str) -> Reply:
    """robots.txt answers with a server error."""
    return Reply(503, "busy") if path == "/robots.txt" else _page("Down", "Down")


SITES = {"workshop": workshop, "softshop": softshop, "tidy": tidy, "down": down}

# (site, rule, path) for every planted fault.
FAULTS = [
    ("workshop", "broken-link", "/missing/"),
    ("workshop", "redirect-chain", "/old-offer/"),
    ("workshop", "canonical-target-error", "/contact/"),
    ("workshop", "noindex-in-sitemap", "/pricing/"),
    ("workshop", "noindex-in-sitemap", "/docs/"),
    ("workshop", "canonical-conflict", "/blog/clamps/"),
    ("workshop", "sitemap-url-error", "/retired/"),
    ("workshop", "sitemap-url-error", "/moved/"),
    ("workshop", "orphan-page", "/orphan-guide/"),
    ("workshop", "title-missing", "/about/"),
    ("workshop", "title-duplicate", "/guide-a/"),
    ("workshop", "title-duplicate", "/guide-b/"),
    ("workshop", "jsonld-invalid", "/blog/vices/"),
    ("workshop", "resources-blocked", "/theme/site.css"),
    ("workshop", "image-alt-missing", "/blog/saws/"),
    ("softshop", "redirect-loop", "/loop-a/"),
    ("softshop", "sitemap-url-blocked", "/private/report/"),
    ("softshop", "soft-404", "/"),
    ("softshop", "ai-search-bot-blocked", "/robots.txt"),
    ("down", "robots-unavailable", "/robots.txt"),
]

# (site, rule a careless tool would report, path, why it is correct).
CORRECT = [
    ("workshop", "noindex-in-sitemap", "/search/", "A search page is noindexed and is not in the sitemap"),
    ("workshop", "multiple-h1", "/blog/files/", "Google says there is no ideal number of headings"),
    ("workshop", "image-alt-missing", "/blog/files/", "A decorative image has an empty alt, as W3C advises"),
    (
        "workshop",
        "title-duplicate",
        "/guide-c/?from=home",
        "The address with a parameter names the clean one as canonical",
    ),
    ("workshop", "orphan-page", "/guide-c/", "It is linked through an address with a parameter"),
    ("workshop", "redirect-chain", "/short/", "One redirect is not a chain"),
    ("workshop", "broken-link", "/members/", "403 means no access, which is not the same as broken"),
    ("workshop", "canonical-target-error", "/blog/page/2/", "Page 2 of a list names itself as canonical"),
    ("tidy", "ai-search-bot-blocked", "/robots.txt", "Only the training bot is blocked, not a search bot"),
    ("tidy", "sitemap-url-blocked", "/notes/drafts/open/", "The longer Allow rule wins over Disallow"),
    ("tidy", "redirect-chain", "/was-help/", "One redirect is not a chain"),
    ("tidy", "llms-txt-missing", "/llms.txt", "Google Search does not use llms.txt"),
    ("tidy", "thin-content", "/help/", "Google says there is no magic word count"),
]
