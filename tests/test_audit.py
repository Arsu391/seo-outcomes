import json
from pathlib import Path

import jsonschema
import pytest

from seo_outcomes import audit, bench, crawl
from seo_outcomes.benchsites import CORRECT, FAULTS, Reply
from seo_outcomes.cli import main
from seo_outcomes.fetch import Fetcher
from seo_outcomes.report import markdown
from seo_outcomes.rules import load, rules, sources

SCHEMA = json.loads((Path(__file__).parents[1] / "schema/report.schema.json").read_text())


@pytest.fixture(scope="module")
def sites():
    with bench.serve() as addresses:
        yield addresses


def read(address, **options):
    return crawl.crawl_site(address, fetcher=Fetcher(delay=0), **options)


def test_own_audit_finds_every_planted_fault_and_nothing_else():
    result = bench.score(bench.run_own_audit())
    assert result["missed"] == []
    assert result["false_alarms"] == []


def test_every_rule_has_a_planted_fault_and_a_known_source():
    assert {rule for _, rule, _ in FAULTS} == set(rules())
    for rule in [*rules().values(), *load()["not_checked"], *load("changes")["types"].values()]:
        assert set(rule["sources"]) <= set(sources())


# The next tests break the auditor on purpose. A perfect score only means something if these are noticed.


def test_benchmark_notices_when_403_is_called_broken(monkeypatch):
    monkeypatch.setattr(audit, "UNCERTAIN", set())
    result = bench.score(bench.run_own_audit())
    assert ["workshop", "broken-link", "/members/"] in [f[:3] for f in result["false_alarms"]]


def test_benchmark_notices_a_missing_header_check(monkeypatch):
    monkeypatch.setattr("seo_outcomes.page.header_noindex", lambda response: False)
    assert ["workshop", "noindex-in-sitemap", "/docs/"] in bench.score(bench.run_own_audit())["missed"]


def test_benchmark_notices_wrong_robots_precedence(monkeypatch):
    def first_match(self, agent, url):
        path = "/" + url.split("/", 3)[3]
        matching = [r for g in self._groups_for(agent) for r in g.rules if r.regex.match(path)]
        return matching[0].allow if matching else True

    monkeypatch.setattr("seo_outcomes.robots.Robots.allowed", first_match)
    result = bench.score(bench.run_own_audit())
    assert ["tidy", "sitemap-url-blocked", "/notes/drafts/open/"] in [f[:3] for f in result["false_alarms"]]


def test_partial_crawl_does_not_claim_orphans(sites):
    partial = read(sites["workshop"], max_pages=5)
    assert not partial.complete
    assert "orphan-page" not in {f.rule for f in audit.find(partial)[0]}


def test_blocked_and_forbidden_urls_are_unverified_not_faults(sites):
    findings, unverified = audit.find(read(sites["workshop"]))
    assert any("/members/" in u for u in unverified)
    assert any("/cart/" in u for u in unverified)
    assert not any("/members/" in f.url or "/cart/" in f.url for f in findings)


def test_robots_error_stops_the_crawl(sites):
    result = read(sites["down"])
    assert result.pages == {}
    assert [f.rule for f in audit.find(result)[0]] == ["robots-unavailable"]


def test_report_matches_schema_and_lists_every_finding(sites):
    for address in sites.values():
        data = audit.report_data(read(address))
        jsonschema.validate(data, SCHEMA)
        text = markdown(data)
        assert all(rules()[f["rule"]]["name"] in text for f in data["findings"])


def test_report_escapes_page_content():
    data = {
        "start": "s",
        "pages_read": 1,
        "urls_requested": 1,
        "complete": True,
        "unverified": [],
        "sitemap_problems": [],
    }
    finding = {"rule": "title-duplicate", "url": "u", "severity": "medium", "kind": "review"}
    text = markdown({**data, "findings": [{**finding, "evidence": "<img src=x> | a\n# b"}]})
    assert "&lt;img src=x> \\| a # b" in text


def test_scorer_handles_other_tools():
    findings = [
        {"site": "workshop", "rule": "404", "url": "http://127.0.0.1:9/missing/"},
        {"site": "workshop", "rule": "h1", "url": "/blog/files/"},
        {"site": "tidy", "rule": "slow", "url": "/"},
    ]
    result = bench.score(findings, {"404": "broken-link", "h1": "multiple-h1"})
    assert (result["found"], result["correct_setups_flagged"], result["outside"]) == (1, 1, 1)
    assert bench.score([])["precision"] is None
    with pytest.raises(ValueError, match="Unknown test site"):
        bench.score([{"site": "x", "rule": "y", "url": "/"}])


def test_faults_and_correct_setups_never_overlap():
    assert not set(FAULTS) & {item[:3] for item in CORRECT}


def custom(monkeypatch, routes):
    def site(path, base):
        reply = routes.get(path, Reply(404))
        return Reply(reply.status, reply.body.replace("BASE", base), reply.type, reply.headers)

    monkeypatch.setattr(bench, "SITES", {"one": site})
    return bench.serve()


def test_hostile_sitemap_is_refused(monkeypatch):
    bomb = '<!DOCTYPE x [<!ENTITY a "aa">]><urlset><url><loc>BASE/&a;</loc></url></urlset>'
    routes = {"/": Reply(body="<title>x</title>"), "/sitemap.xml": Reply(body=bomb, type="text/xml")}
    with custom(monkeypatch, routes) as addresses:
        result = read(addresses["one"])
    assert result.sitemap_urls == []
    assert "not a plain XML sitemap" in result.sitemap_problems[0]


def test_crawl_stays_on_the_site(monkeypatch):
    routes = {
        "/": Reply(body='<title>x</title><a href="https://other.invalid/">o</a><a href="/away/">a</a>'),
        "/away/": Reply(302, headers={"Location": "https://other.invalid/"}),
    }
    with custom(monkeypatch, routes) as addresses:
        result = read(addresses["one"])
    assert all(url.startswith("http://127.0.0.1") for url in result.visits)
    assert {f.rule for f in audit.find(result)[0]} == set()


@pytest.mark.parametrize(
    ("routes", "message"),
    [
        ({"/": Reply(403)}, "returned 403"),
        ({"/": Reply(body="%PDF", type="application/pdf")}, "not an HTML page"),
        ({"/": Reply(), "/robots.txt": Reply(body="User-agent: *\nDisallow: /")}, "does not let this tool"),
    ],
)
def test_an_unreadable_site_is_an_error_and_not_a_clean_report(monkeypatch, routes, message):
    with custom(monkeypatch, routes) as addresses, pytest.raises(ValueError, match=message):
        read(addresses["one"])


def test_crawl_stops_when_asked_to_slow_down(monkeypatch):
    routes = {"/": Reply(body='<title>x</title><a href="/a/">a</a><a href="/b/">b</a>'), "/a/": Reply(429)}
    with custom(monkeypatch, routes) as addresses:
        result = read(addresses["one"])
        data = audit.report_data(result)
    assert not data["complete"]
    assert not any("/b/" in url for url in result.visits)
    assert "fewer requests" in data["unverified"][0]


def test_sitemap_for_another_host_is_mentioned(monkeypatch):
    listing = "<urlset><url><loc>https://www.other.invalid/a</loc></url></urlset>"
    routes = {"/": Reply(body="<title>x</title>"), "/sitemap.xml": Reply(body=listing, type="text/xml")}
    with custom(monkeypatch, routes) as addresses:
        result = read(addresses["one"])
    assert "1 sitemap URL(s) are not on" in result.sitemap_problems[0]


def test_command_line(sites, tmp_path, capsys):
    assert main(["audit", sites["tidy"], "--delay", "0.2", "--out", str(tmp_path), "--fail-on", "low"]) == 0
    assert "found no problems" in (tmp_path / "report.md").read_text()
    assert main(["audit", sites["down"], "--delay", "0.2", "--out", str(tmp_path), "--fail-on", "high"]) == 1
    assert main(["bench", "run"]) == 0
    assert "20 of 20" in capsys.readouterr().out
    assert main(["audit", "ftp://x", "--out", str(tmp_path)]) == 2
    assert main(["audit", "http://127.0.0.1:1/", "--out", str(tmp_path)]) == 2
    assert main(["check", sites["tidy"] + "/help/", "--title", "Help", "--indexable"]) == 0
    assert main(["check", sites["workshop"] + "/pricing/", "--indexable"]) == 1
    assert main(["check", sites["workshop"] + "/cart/"]) == 2
    assert main(["rules"]) == main(["types"]) == 0
