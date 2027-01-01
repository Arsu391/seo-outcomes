import gzip

import pytest

from seo_outcomes.fetch import Response, _inflate, clean_url
from seo_outcomes.page import parse_page

URL = "https://example.com/a/"


def page(html: str, *headers: tuple[str, str]):
    return parse_page(
        Response(URL, 200, [("Content-Type", "text/html; charset=utf-8"), *headers], html.encode())
    )


def test_title_ignores_svg_and_spacing():
    assert page("<svg><title>Icon</title></svg><title>\n Real  title </title>").title == "Real title"
    assert page("<title> </title>").title is None


@pytest.mark.parametrize(
    ("html", "headers", "where"),
    [
        ('<meta name="ROBOTS" content="NoIndex, follow">', [], "robots meta tag"),
        ('<meta name="googlebot" content="none">', [], "robots meta tag"),
        ('<meta name="robots" content="index">', [], ""),
        ('<meta name="bingbot" content="noindex">', [], ""),
        ("", [("X-Robots-Tag", "noindex")], "X-Robots-Tag header"),
        ("", [("x-robots-tag", "googlebot: noindex")], "X-Robots-Tag header"),
        ("", [("X-Robots-Tag", "otherbot: noindex")], ""),
        ("", [("X-Robots-Tag", "max-snippet: 20, noindex")], "X-Robots-Tag header"),
        ("", [("X-Robots-Tag", "nofollow"), ("X-Robots-Tag", "noindex")], "X-Robots-Tag header"),
    ],
)
def test_noindex(html, headers, where):
    assert page(html, *headers).noindex == where


def test_canonicals_from_html_and_header_are_merged():
    found = page('<link rel="canonical" href="/a/#top">', ("Link", f'<{URL}>; rel="canonical"')).canonicals
    assert found == [URL]
    found = page('<link rel="canonical" href="/b/">', ("Link", f'<{URL}>; rel="canonical"')).canonicals
    assert found == ["https://example.com/b/", URL]
    assert page("", ("Link", '</s.css>; rel="preload"')).canonicals == []


def test_links_respect_base_and_skip_other_schemes():
    found = page('<base href="/x/"><a href="y">1</a><a href="mailto:a@b.c">2</a><a href="#z">3</a><a>4</a>')
    assert found.links == ["https://example.com/x/y", "https://example.com/x/"]


def test_images_and_json():
    found = page('<img src="a.png"><img src="b.png" alt=""><img src="c.png" alt>')
    assert found.images_without_alt == ["a.png"]
    found = page('<script type="application/ld+json">{"a": 1,}</script><script>{bad}</script>')
    assert len(found.jsonld_errors) == 1


def test_template_content_is_ignored():
    assert page('<template><a href="/hidden/">x</a></template>').links == []


def test_clean_url():
    assert clean_url("HTTPS://Example.com:443") == "https://example.com/"
    assert clean_url("/caf é", "https://example.com") == "https://example.com/caf%20%C3%A9"
    for bad in ("javascript:alert(1)", "tel:1", "http://", "http://[bad", "https://example.com:port/"):
        assert clean_url(bad) is None


def test_broken_gzip_does_not_crash():
    assert _inflate(gzip.compress(b"hello")) == b"hello"
    assert _inflate(b"\x1f\x8bnot gzip") == b""
