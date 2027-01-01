import pytest

from seo_outcomes.robots import Robots

SITE = "https://example.com"


@pytest.mark.parametrize(
    ("text", "path", "allowed"),
    [
        ("User-agent: *\nDisallow: /a", "/a/b", False),
        ("User-agent: *\nDisallow: /a\nAllow: /a/b", "/a/b", True),
        ("User-agent: *\nAllow: /a/b\nDisallow: /a", "/a/b", True),  # order does not matter
        ("User-agent: *\nDisallow: /page\nAllow: /page", "/page", True),  # a tie goes to allow
        ("User-agent: *\nDisallow: /*.pdf$", "/x.pdf", False),
        ("User-agent: *\nDisallow: /*.pdf$", "/x.pdf?v=1", True),
        ("User-agent: *\nDisallow: /*?sort=", "/shop?sort=new", False),
        ("User-agent: *\nDisallow:", "/a", True),
        ("User-agent: *\nDisallow: /", "/robots.txt", True),
        ("User-agent: other\nUser-agent: Googlebot\nDisallow: /", "/a", False),
        (
            "User-agent: Googlebot\nDisallow: /g\n\nUser-agent: *\nDisallow: /",
            "/a",
            True,
        ),  # groups do not mix
        ("User-agent: googlebot\nDisallow: /a\n\nUser-agent: Googlebot\nDisallow: /b", "/b", False),
        ("User-agent: *\nDisallow: /café", "/caf%C3%A9", False),
        ("# comment\nUser-agent: * # all\nDisallow: /a # no", "/a", False),
        ("", "/a", True),
    ],
)
def test_matching(text, path, allowed):
    assert Robots(text).allowed("Googlebot", SITE + path) is allowed


@pytest.mark.parametrize(
    ("status", "unavailable"), [(200, False), (404, False), (429, True), (503, True), (0, True)]
)
def test_status(status, unavailable):
    robots = Robots("User-agent: *\nDisallow: /", status)
    assert robots.unavailable is unavailable
    if status == 404:
        assert robots.allowed("Googlebot", SITE + "/a")


def test_crawl_delay_and_sitemaps():
    robots = Robots("Sitemap: https://example.com/s.xml\nUser-agent: *\nCrawl-delay: 4\nDisallow: /x")
    assert robots.crawl_delay("anything") == 4
    assert robots.sitemaps == ["https://example.com/s.xml"]
